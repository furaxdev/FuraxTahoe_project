"""Generates the personalized instructions page shown on the phone.

Pure HTML generation: no network calls, no file writes outside the
path the caller gives it. Publishing the result (e.g. to Vercel) is
a separate, explicit step this module deliberately doesn't do - it
only produces the static file.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "vercel-site"


@dataclass
class InstallContext:
    partition_path: str
    partition_size_human: str
    efi_dir: str
    macos_target: str = "macOS Tahoe 26"


def render_instructions_html(ctx: InstallContext) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FuraxTahoe — Install Instructions</title>
<style>
  :root {{
    --bg: #F5F5F7;
    --card-bg: #FFFFFF;
    --text-primary: #1D1D1F;
    --text-secondary: #6E6E73;
    --accent: #2E6FD6;
    --border: #E3E3E6;
    --danger: #D64545;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text-primary);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    padding: 24px 16px 60px;
  }}
  .wrap {{ max-width: 640px; margin: 0 auto; }}
  .header {{ text-align: center; margin-bottom: 28px; }}
  .header img {{ width: 72px; height: 72px; border-radius: 18px; margin-bottom: 12px; }}
  .header h1 {{ font-size: 22px; margin: 0 0 4px; }}
  .header p {{ color: var(--text-secondary); font-size: 14px; margin: 0; }}
  .card {{
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 18px 20px;
    margin-bottom: 16px;
  }}
  .card h2 {{ font-size: 15px; margin: 0 0 8px; }}
  .card p, .card li {{ font-size: 14px; line-height: 1.5; color: var(--text-primary); }}
  .mono {{ font-family: ui-monospace, Menlo, monospace; font-size: 13px; background: var(--bg); padding: 2px 6px; border-radius: 6px; word-break: break-all; }}
  .warning {{ border-color: #F0C5C5; background: #FFF6F6; }}
  .warning h2 {{ color: var(--danger); }}
  ol {{ margin: 0; padding-left: 20px; }}
  li {{ margin-bottom: 10px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <img src="logo_256.png" alt="FuraxTahoe">
    <h1>FuraxTahoe</h1>
    <p>Installation instructions for your ThinkPad L540</p>
  </div>

  <div class="card warning">
    <h2>⚠️ Before you start</h2>
    <p>The ThinkPad L540's Intel HD 4600 iGPU has no official graphics support on macOS 13+. Running {ctx.macos_target} is experimental — graphics acceleration is not guaranteed to work. If the screen stays black after boot, that's expected; see the troubleshooting section below.</p>
  </div>

  <div class="card">
    <h2>Your build</h2>
    <p>Target partition: <span class="mono">{ctx.partition_path}</span> ({ctx.partition_size_human})</p>
    <p>EFI generated at: <span class="mono">{ctx.efi_dir}</span></p>
    <p>Target OS: {ctx.macos_target}</p>
  </div>

  <div class="card">
    <h2>Steps</h2>
    <ol>
      <li>Copy the generated <span class="mono">EFI/</span> folder onto the EFI System Partition of your disk (the FAT32 partition, usually <span class="mono">/dev/sda1</span>).</li>
      <li>Reboot and enter your BIOS boot menu (usually F12 on ThinkPads).</li>
      <li>Select the OpenCore bootloader entry.</li>
      <li>In the OpenCore picker, choose <strong>macOS Base System</strong> to start the installer.</li>
      <li>Follow the on-screen macOS installer steps, selecting <span class="mono">{ctx.partition_path}</span> as the install destination.</li>
      <li>The machine will reboot several times during installation — always re-select the OpenCore entry if asked.</li>
    </ol>
  </div>

  <div class="card">
    <h2>If the screen stays black</h2>
    <p>This is the most likely failure point on this hardware. Try, in order:</p>
    <ol>
      <li>Wait at least 2 full minutes — the first boot can be very slow without acceleration.</li>
      <li>If still black, reboot and remove <span class="mono">WhateverGreen.kext</span> from <span class="mono">config.plist</span>'s Kernel &gt; Add (or set its <span class="mono">MaxKernel</span> to an older value) to fall back to non-accelerated graphics.</li>
      <li>Connect an external monitor via HDMI/VGA — sometimes only the internal panel fails to initialize.</li>
    </ol>
  </div>

  <div class="card">
    <h2>Dual-boot with Arch Linux</h2>
    <p>OpenCore is configured to detect your existing Arch Linux installation automatically via <span class="mono">OpenLinuxBoot.efi</span>. It should appear in the boot picker alongside macOS once installed.</p>
  </div>
</div>
</body>
</html>
"""


def write_instructions(ctx: InstallContext, outdir: Path) -> Path:
    """Writes the instructions page (and its logo) to outdir. Pure
    local file write - publishing is a separate step.
    """
    outdir.mkdir(parents=True, exist_ok=True)

    html = render_instructions_html(ctx)
    html_path = outdir / "index.html"
    html_path.write_text(html, encoding="utf-8")

    logo_src = TEMPLATE_DIR / "logo_256.png"
    if logo_src.exists():
        (outdir / "logo_256.png").write_bytes(logo_src.read_bytes())

    return html_path
