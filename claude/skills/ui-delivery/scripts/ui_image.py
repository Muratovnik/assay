"""Locate possible adjacent repeated phrases in one local PNG using Windows OCR."""
import ctypes
import json
import os
import re
import stat
import subprocess
import sys
import unicodedata
from pathlib import Path, PureWindowsPath
from typing import NamedTuple

MAX_BYTES = 16 * 1024 * 1024
MAX_WORDS = 8192
MAX_PHRASE = 12
MAX_RESULTS = 20

# The only OCR text channel is a private pipe. Neither paths nor recognized
# words are substituted into a command or sent to a terminal.
OCR = r"""
$ErrorActionPreference = 'Stop'
if (-not [Console]::IsOutputRedirected -or -not [Console]::IsInputRedirected) { exit 2 }
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and
    $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
function Read-Operation($operation, [Type]$resultType) {
    $task = $asTask.MakeGenericMethod($resultType).Invoke($null, @($operation))
    $task.GetAwaiter().GetResult()
}
$bytes = New-Object System.IO.MemoryStream
try {
    [Console]::OpenStandardInput().CopyTo($bytes)
    $bytes.Position = 0
    $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($bytes)
    $ocrType = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
    $language = $ocrType::AvailableRecognizerLanguages | Where-Object { $_.LanguageTag -eq $env:UI_IMAGE_LANGUAGE }
    if (-not $language) { exit 2 }
    $engine = $ocrType::TryCreateFromLanguage($language)
    $decoderType = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
    $decoder = Read-Operation ($decoderType::CreateAsync($decoderType::PngDecoderId, $stream)) $decoderType
    if ($decoder.PixelWidth -gt $ocrType::MaxImageDimension -or
        $decoder.PixelHeight -gt $ocrType::MaxImageDimension -or
        $decoder.PixelWidth * $decoder.PixelHeight -gt 16777216) { exit 2 }
    $bitmap = Read-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
    $result = Read-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
    $words = New-Object System.Collections.ArrayList
    foreach ($line in $result.Lines) {
        foreach ($word in $line.Words) {
            if ($words.Count -ge [int]$env:UI_IMAGE_LIMIT -or $word.Text.Length -gt 256) { exit 2 }
            $r = $word.BoundingRect
            [void]$words.Add(@($word.Text, [int]$r.X, [int]$r.Y, [int]$r.Width, [int]$r.Height))
        }
    }
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    [Console]::Write((ConvertTo-Json -InputObject $words -Depth 3 -Compress))
} finally {
    if ($bitmap) { $bitmap.Dispose() }
    if ($stream) { $stream.Dispose() }
    $bytes.Dispose()
}
"""


def reserved(part):
    if hasattr(os.path, 'isreserved'):
        return os.path.isreserved(part)
    return PureWindowsPath(part).is_reserved()


def read_png(name):
    if sys.platform != 'win32':
        raise OSError
    raw = PureWindowsPath(name)
    if raw.drive.startswith('\\') or (raw.drive and not raw.root):
        raise ValueError
    path = Path(os.path.abspath(name))
    if (path.suffix.lower() != '.png' or not re.fullmatch('[a-zA-Z]:', path.drive)
            or any(':' in part or part.endswith((' ', '.')) or reserved(part)
                   for part in path.parts[1:])):
        raise ValueError
    if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3):
        raise ValueError
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if info.st_file_attributes & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE):
            raise ValueError
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= MAX_BYTES:
        raise ValueError
    with path.open('rb') as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) != info.st_size or not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError
    return data


def recognize(data, language):
    powershell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    run = subprocess.run(
        [str(powershell), '-NoProfile', '-NonInteractive', '-Command', OCR],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=20,
        env=dict(os.environ, UI_IMAGE_LANGUAGE=language, UI_IMAGE_LIMIT=str(MAX_WORDS)),
    )
    words = json.loads(run.stdout)
    if not isinstance(words, list) or not 0 < len(words) <= MAX_WORDS:
        raise ValueError
    return words


class Box(NamedTuple):
    x: int
    y: int
    width: int
    height: int

    def follows(self, prev, separator):
        scale = max(prev.height, self.height)
        if scale > 2 * min(prev.height, self.height):
            return False
        if abs(self.y - prev.y) <= scale * 0.6:
            return prev.x < self.x and self.x - prev.x - prev.width <= (3 if separator else 2) * scale
        return 0 < self.y - prev.y <= 2.4 * scale and self.x < prev.x

    def aligned_row(self, prev):
        return self.y > prev.y + prev.height * 0.6 and abs(self.x - prev.x) <= prev.height


def bounds(boxes):
    left = min(b.x for b in boxes)
    top = min(b.y for b in boxes)
    return dict(x=left, y=top, width=max(b.x + b.width for b in boxes) - left,
                height=max(b.y + b.height for b in boxes) - top)


def candidates(words):
    tokens, boxes, breaks = [], [], set()
    separator = False
    for word, x, y, w, h in words:
        box = Box(x, y, w, h)
        if (not isinstance(word, str) or any(type(n) is not int for n in box)
                or min(x, y) < 0 or min(w, h) <= 0):
            raise ValueError
        text = unicodedata.normalize('NFD', word.casefold())
        text = ''.join(c for c in text if not unicodedata.combining(c))
        parts = re.findall(r'[^\W_]+', text)
        if not parts:
            separator = True
            continue
        if boxes and not box.follows(boxes[-1], separator):
            breaks.add(len(tokens))
        separator = False
        tokens.extend(parts)
        boxes.extend([box] * len(parts))
        if len(tokens) > MAX_WORDS:
            raise ValueError
    if not tokens:
        raise ValueError

    results = []
    start = 0
    while start < len(tokens) and len(results) < MAX_RESULTS:
        for size in range(min(MAX_PHRASE, (len(tokens) - start) // 2), 1, -1):
            mid, end = start + size, start + 2 * size
            phrase = tokens[start:mid]
            if phrase != tokens[mid:end] or not any(c.isalpha() for c in ''.join(phrase)):
                continue
            if boxes[mid].aligned_row(boxes[start]) or any(i in breaks for i in range(start + 1, end)):
                continue
            results.append(bounds(boxes[start:end]))
            start = end
            break
        else:
            start += 1
    return results


def main(argv):
    if (len(argv) != 3 or argv[0] != '--language'
            or not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', argv[1])):
        print('ui-image: invalid arguments', file=sys.stderr)
        return 2
    try:
        results = candidates(recognize(read_png(argv[2]), argv[1]))
    except (OSError, ValueError, subprocess.SubprocessError):
        print('ui-image: local PNG or OCR evidence unavailable', file=sys.stderr)
        return 2
    except Exception:
        # A traceback can disclose the command, local paths or evidence.
        print('ui-image: unexpected processing failure', file=sys.stderr)
        return 2
    print(json.dumps(dict(count=len(results), candidates=results)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
