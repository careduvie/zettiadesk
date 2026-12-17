"""Gerador de ícones multi-resolução (.ico e .svg) para o cliente ZettiaDesk."""

from __future__ import annotations

import argparse
import io
import os
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable

ICON_SIZES: tuple[int, ...] = (16, 32, 48, 64, 128, 256)

ZETTIA_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="zGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#34d399" />
      <stop offset="100%" stop-color="#10b981" />
    </linearGradient>
  </defs>
  <rect width="256" height="256" rx="56" fill="#0f172a" />
  <rect x="10" y="10" width="236" height="236" rx="48" fill="none" stroke="#10b981" stroke-opacity="0.35" stroke-width="4" />
  <path d="M68 74 H188 L98 182 H188" fill="none" stroke="url(#zGrad)" stroke-width="24" stroke-linecap="round" stroke-linejoin="round" />
  <circle cx="188" cy="74" r="14" fill="#34d399" />
  <circle cx="68" cy="182" r="14" fill="#10b981" />
</svg>
"""


def _render_png_frames_with_pillow(source_path: Path, sizes: Iterable[int]) -> list[tuple[int, bytes]]:
    """Renderiza quadros PNG quadrados RGBA usando Pillow."""
    from PIL import Image  # type: ignore

    frames: list[tuple[int, bytes]] = []
    with Image.open(source_path) as img:
        rgba = img.convert("RGBA")
        for size in sizes:
            canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            copy = rgba.copy()
            copy.thumbnail((size, size), Image.Resampling.LANCZOS)
            offset_x = (size - copy.width) // 2
            offset_y = (size - copy.height) // 2
            canvas.paste(copy, (offset_x, offset_y), copy)
            buf = io.BytesIO()
            canvas.save(buf, format="PNG")
            frames.append((size, buf.getvalue()))
    return frames


def _render_png_frames_with_dotnet(source_path: Path, sizes: Iterable[int]) -> list[tuple[int, bytes]]:
    """Fallback nativo para Windows usando System.Drawing via PowerShell."""
    if os.name != "nt":
        raise RuntimeError(
            "Pillow nao encontrado e fallback System.Drawing disponivel apenas no Windows."
        )

    size_list = list(sizes)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        sizes_literal = ",".join(str(s) for s in size_list)
        ps_script = f"""
Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile('{str(source_path).replace("'", "''")}')
try {{
  foreach ($s in @({sizes_literal})) {{
    $bmp = New-Object System.Drawing.Bitmap($s, $s, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {{
      $g.Clear([System.Drawing.Color]::Transparent)
      $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
      $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
      $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
      $ratio = [Math]::Min($s / $src.Width, $s / $src.Height)
      $w = [Math]::Max(1, [int][Math]::Round($src.Width * $ratio))
      $h = [Math]::Max(1, [int][Math]::Round($src.Height * $ratio))
      $x = [int](($s - $w) / 2)
      $y = [int](($s - $h) / 2)
      $g.DrawImage($src, $x, $y, $w, $h)
    }} finally {{
      $g.Dispose()
    }}
    $out = Join-Path '{str(tmp_path).replace("'", "''")}' ("frame_$s.png")
    $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
  }}
}} finally {{
  $src.Dispose()
}}
"""
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Falha ao renderizar PNGs via System.Drawing: {proc.stderr.strip()}"
            )

        frames: list[tuple[int, bytes]] = []
        for size in size_list:
            frame_file = tmp_path / f"frame_{size}.png"
            frames.append((size, frame_file.read_bytes()))
        return frames


def build_ico_from_png_frames(frames: list[tuple[int, bytes]]) -> bytes:
    """Empacota uma lista de (tamanho, bytes_png) no formato binário .ico."""
    if not frames:
        raise ValueError("Nenhum quadro PNG fornecido para gerar o arquivo .ico.")

    count = len(frames)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + (16 * count)
    entries: list[bytes] = []
    payloads: list[bytes] = []

    for size, png_bytes in frames:
        width_byte = 0 if size >= 256 else size
        height_byte = 0 if size >= 256 else size
        entry = struct.pack(
            "<BBBBHHII",
            width_byte,
            height_byte,
            0,  # Sem paleta de cores
            0,  # Reservado
            1,  # Planos de cor
            32,  # Bits por pixel
            len(png_bytes),
            offset,
        )
        entries.append(entry)
        payloads.append(png_bytes)
        offset += len(png_bytes)

    return header + b"".join(entries) + b"".join(payloads)


def _render_portable_label_with_pillow(output_path: Path) -> None:
    """Renderiza imagem 96x32 com texto 'ZettiaDesk' em #34D399 sobre #0F172A usando Pillow."""
    from PIL import Image, ImageDraw, ImageFont  # type: ignore

    img = Image.new("RGBA", (96, 32), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    font = None
    for candidate in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "arial.ttf"):
        try:
            font = ImageFont.truetype(candidate, 13)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), "ZettiaDesk", font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = max(0, (96 - text_w) // 2 - bbox[0])
    y = max(0, (32 - text_h) // 2 - bbox[1])
    draw.text((x, y), "ZettiaDesk", fill=(52, 211, 153, 255), font=font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")


def _render_portable_label_with_dotnet(output_path: Path) -> None:
    """Fallback nativo para Windows renderizando portable_label.png via System.Drawing."""
    if os.name != "nt":
        raise RuntimeError(
            "Pillow nao encontrado e fallback System.Drawing disponivel apenas no Windows."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    escaped_out = str(output_path).replace("'", "''")
    ps_script = f"""
Add-Type -AssemblyName System.Drawing
$bmp = New-Object System.Drawing.Bitmap(96, 32, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
try {{
  $g.Clear([System.Drawing.Color]::FromArgb(255, 15, 23, 42))
  $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
  $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
  $font = New-Object System.Drawing.Font('Segoe UI', 10, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Point)
  $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 52, 211, 153))
  $sf = New-Object System.Drawing.StringFormat
  $sf.Alignment = [System.Drawing.StringAlignment]::Center
  $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
  $rect = New-Object System.Drawing.RectangleF(0, 0, 96, 32)
  $g.DrawString('ZettiaDesk', $font, $brush, $rect, $sf)
  $sf.Dispose()
  $brush.Dispose()
  $font.Dispose()
}} finally {{
  $g.Dispose()
}}
$bmp.Save('{escaped_out}', [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
"""
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Falha ao renderizar portable_label.png via System.Drawing: {proc.stderr.strip()}"
        )


def generate_portable_label(output_label: Path) -> None:
    """Gera o PNG 96x32 exibido no splash de carregamento do executável portátil."""
    try:
        _render_portable_label_with_pillow(output_label)
    except ImportError:
        _render_portable_label_with_dotnet(output_label)


def generate_icons(source_image: Path, output_ico: Path, output_svg: Path, output_label: Path | None = None) -> None:
    """Gera o arquivo app_icon.ico multi-resolução, o icon.svg vetorial e o label portátil."""
    if not source_image.is_file():
        raise FileNotFoundError(f"Imagem de origem não encontrada: {source_image}")

    try:
        frames = _render_png_frames_with_pillow(source_image, ICON_SIZES)
    except ImportError:
        frames = _render_png_frames_with_dotnet(source_image, ICON_SIZES)

    ico_bytes = build_ico_from_png_frames(frames)
    output_ico.parent.mkdir(parents=True, exist_ok=True)
    output_ico.write_bytes(ico_bytes)

    output_svg.parent.mkdir(parents=True, exist_ok=True)
    output_svg.write_text(ZETTIA_ICON_SVG, encoding="utf-8")

    if output_label is not None:
        generate_portable_label(output_label)


def main() -> None:
    default_dir = Path(__file__).resolve().parent / "assets"
    parser = argparse.ArgumentParser(description="Gerador de ícones do ZettiaDesk")
    parser.add_argument(
        "--source",
        type=Path,
        default=default_dir / "logo.png",
        help="Caminho da imagem de origem (PNG/JPG)",
    )
    parser.add_argument(
        "--output-ico",
        type=Path,
        default=default_dir / "app_icon.ico",
        help="Caminho de saída do arquivo .ico",
    )
    parser.add_argument(
        "--output-svg",
        type=Path,
        default=default_dir / "icon.svg",
        help="Caminho de saída do arquivo .svg",
    )
    parser.add_argument(
        "--output-label",
        type=Path,
        default=default_dir / "portable_label.png",
        help="Caminho de saída do label PNG (96x32) do splash portátil",
    )
    args = parser.parse_args()
    generate_icons(args.source, args.output_ico, args.output_svg, args.output_label)
    print(f"Ícones gerados com sucesso: {args.output_ico}, {args.output_svg} e {args.output_label}")


if __name__ == "__main__":
    main()
