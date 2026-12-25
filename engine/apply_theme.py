#!/usr/bin/env python3
"""Apply an NXForge theme to a checked-out NXNative tree (runner only).

Usage:
  apply_theme.py --nxnative <path> --color '#2563EB' \
      [--background <image file>] [--style pill|angled|plaque|brush|outline]

Patches are small, anchored text replacements. Every patch is optional:
if an anchor is missing (upstream changed), that piece is skipped with a
warning and the build continues with the normal look.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path


def hex_to_rgb(value: str):
    value = value.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
        raise SystemExit(f"theme_color must be a hex color like #2563EB, got: {value!r}")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def patch(path: Path, old: str, new: str, label: str) -> bool:
    if not path.is_file():
        print(f"::warning::theme: {path} not found, skipping {label}")
        return False
    text = path.read_text()
    if old not in text:
        print(f"::warning::theme: anchor for {label} not found in {path.name}, skipping")
        return False
    path.write_text(text.replace(old, new, 1))
    print(f"theme: applied {label}")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nxnative", required=True, help="path to checked-out NXNative")
    ap.add_argument("--color", required=True, help="hex accent color, e.g. #2563EB")
    ap.add_argument("--background", help="background image file to bundle")
    ap.add_argument("--logo", help="transparent logo PNG file to bundle")
    ap.add_argument("--style", default="pill",
                    choices=["pill", "angled", "plaque", "brush", "outline"])
    args = ap.parse_args()

    r, g, b = hex_to_rgb(args.color)
    accent = f"Color(red: {r:.3f}, green: {g:.3f}, blue: {b:.3f})"
    src = Path(args.nxnative) / "dm/ios/Sources"
    launcher = src / "Launcher.swift"
    rows = src / "LauncherRow.swift"

    # 1. Accent color everywhere SwiftUI uses .accentColor / tint in launcher.
    patch(launcher, ".preferredColorScheme(.dark)",
          f".preferredColorScheme(.dark)\n        .tint({accent})", "launcher tint")

    # 2. Background image behind the launcher (bundled as dm/theme-bg.jpg,
    #    copied into the app by the workflow step that calls this script).
    if args.background:
        bg = Path(args.background)
        if bg.is_file():
            dest_dir = src  # Sources/ is bundled as resources by xcodegen
            shutil.copyfile(bg, dest_dir / "theme-bg.jpg")
            patch(
                launcher,
                ".background(Surface.ground.ignoresSafeArea())",
                ".background(\n"
                "            ZStack {\n"
                "                Surface.ground\n"
                "                if let ui = UIImage(contentsOfFile: Bundle.main.path(forResource: \"theme-bg\", ofType: \"jpg\") ?? \"\") {\n"
                "                    Image(uiImage: ui).resizable().scaledToFill().opacity(0.55)\n"
                "                }\n"
                "                Color.black.opacity(0.35)\n"
                "            }.ignoresSafeArea()\n"
                "        )",
                "launcher background image",
            )
        else:
            print(f"::warning::theme: background {bg} not found, skipping")

    # 3. Play button style preset (shape only; color comes from tint).
    radius = {"pill": 999, "angled": 4, "plaque": 10, "brush": 2, "outline": 12}[args.style]
    if args.style == "outline":
        style_code = f"button.buttonStyle(.plain).padding(.vertical, 14).background(RoundedRectangle(cornerRadius: {radius}).stroke({accent}, lineWidth: 2)).foregroundStyle({accent})"
    else:
        style_code = f"button.buttonStyle(.plain).padding(.vertical, 14).background(RoundedRectangle(cornerRadius: {radius}).fill({accent})).foregroundStyle(.white)"
    patch(launcher, "if #available(iOS 26.0, *) { button.buttonStyle(.glassProminent) } else { button.buttonStyle(.borderedProminent) }",
          style_code,
          f"play button style ({args.style})")

    # 4. Inner settings rows: accent the selected/changed markers.
    patch(rows, "enum Surface {",
          f"enum Surface {{\n    static let themeAccent = {accent}",
          "settings accent color")

    # 5. Touch controls: recolor idle/pressed/line/ring/text in DmGamepad.m.
    ui = f"[UIColor colorWithRed:{r:.3f} green:{g:.3f} blue:{b:.3f} alpha:%s]"
    patch(src / "DmGamepad.m",
          "k_idle = [UIColor colorWithWhite:1 alpha:0.14]; k_on = [UIColor colorWithWhite:1 alpha:0.45]; k_line = [UIColor colorWithWhite:1 alpha:0.38];",
          f"k_idle = {ui % '0.55'}; k_on = {ui % '1.0'}; k_line = {ui % '0.90'};",
          "touch control colors")
    patch(src / "DmGamepad.m",
          "k_ringFill = [UIColor colorWithWhite:1 alpha:0.06]; k_text = [UIColor colorWithWhite:1 alpha:0.6];",
          f"k_ringFill = {ui % '0.18'}; k_text = {ui % '0.95'};",
          "touch ring/text colors")

    # 6. Game logo (transparent PNG) in the header, Huzaifa-style.
    if args.logo and Path(args.logo).is_file():
        shutil.copyfile(args.logo, src / "theme-logo.png")
        patch(launcher,
              "GameIcon(art: appIcon().map { Image(uiImage: $0) }, side: size)",
              "if let logo = UIImage(contentsOfFile: Bundle.main.path(forResource: \"theme-logo\", ofType: \"png\") ?? \"\") {\n"
              "                Image(uiImage: logo).resizable().scaledToFit().frame(maxWidth: 320, maxHeight: 110)\n"
              "            } else {\n"
              "                GameIcon(art: appIcon().map { Image(uiImage: $0) }, side: size)\n"
              "            }",
              "game logo")

    # 7. Layout: translucent setting boxes so the art shows through.
    patch(rows,
          "static let box = Color(uiColor: UIColor { $0.userInterfaceStyle == .dark ? UIColor(white: 0.18, alpha: 1) : .white })",
          "static let box = Color.black.opacity(0.55)",
          "translucent boxes")

    # 8. List layout: no cards, rows sit directly on the art.
    patch(rows,
          ".background(Surface.box, in: RoundedRectangle(cornerRadius: 14, style: .continuous))",
          ".background(Color.black.opacity(0.35), in: RoundedRectangle(cornerRadius: 4, style: .continuous))",
          "list layout boxes")
    patch(launcher,
          "VStack(spacing: size > 72 ? 14 : 8) {",
          "VStack(alignment: .leading, spacing: size > 72 ? 14 : 8) {",
          "left-aligned header")

    # 9. Opacity-scaled control colors (applyOpacity recomputes them white).
    for var, alpha in [("_cIdle", "0.55"), ("_cOn", "0.90"), ("_cLine", "1.0"), ("_cRingFill", "0.25"), ("_cText", "1.0")]:
        old = {"_cIdle": "0.14", "_cOn": "0.45", "_cLine": "0.38", "_cRingFill": "0.06", "_cText": "0.6"}[var]
        patch(src / "DmGamepad.m",
              f"{var} = [UIColor colorWithWhite:1 alpha:{old} * op];",
              f"{var} = [UIColor colorWithRed:{r:.3f} green:{g:.3f} blue:{b:.3f} alpha:{alpha} * op];",
              f"control {var}")

        patch(launcher,
              "Text((info(\"CFBundleDisplayName\") as? String) ?? \"Game\")",
              "Text(UIImage(contentsOfFile: Bundle.main.path(forResource: \"theme-logo\", ofType: \"png\") ?? \"\") == nil ? ((info(\"CFBundleDisplayName\") as? String) ?? \"Game\") : \"\")",
              "hide name when logo present")

    print("theme: done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
