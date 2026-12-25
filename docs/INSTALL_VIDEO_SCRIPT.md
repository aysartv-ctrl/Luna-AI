# Install video script (public beta)

**Length:** about 3 minutes  
**On-screen title:** Luna AI public beta — install without a terminal

## Scene 1 — Download (0:00-0:30)

Show the GitHub pre-release page. Download the Windows installer and `SHA256SUMS.txt`. Narration: "These beta installers are unsigned. We verify the SHA-256 hash before opening the file."

## Scene 2 — Verify the hash (0:30-0:55)

PowerShell: `Get-FileHash`. Compare with `SHA256SUMS.txt`. Narration: "If the hashes differ, stop and download again."

## Scene 3 — SmartScreen (0:55-1:20)

Show the SmartScreen prompt. Narration: "Windows warns because the beta is unsigned. After the hash matches, choose More info, then Run anyway."

## Scene 4 — Install and shortcuts (1:20-1:50)

Run the NSIS installer. Show Desktop and Start Menu shortcuts. Narration: "No Python, Node, or terminal window is required."

## Scene 5 — First launch (1:50-2:25)

Open Luna AI. Show Demo Mode banner and a simulated chat reply labeled Demo / Simulated. Narration: "The app starts its own local backend and stores data in AppData, so upgrades keep your workspace."

## Scene 6 — Optional live provider (2:25-2:45)

Open Providers, paste a key, click Test Connection. Narration: "Keys stay on this machine and are never shown in full after save."

## Scene 7 — Uninstall note (2:45-3:00)

Show Apps & Features uninstall. Narration: "Uninstall removes the app. You can keep or delete the LunaAI data folder."
