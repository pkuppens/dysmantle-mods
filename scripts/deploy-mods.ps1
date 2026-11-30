# Copy each mod in my-mods\ to "<Documents>\DYSMANTLE Mods\<mod>" (where the game loads docs:// mods from).
# Each deployed mod folder is replaced as a whole (stale files are removed). Only folders with a mod-info.xml are deployed; drafts without one (e.g. easy-mode-draft) are skipped.
. "$PSScriptRoot\common.ps1"
New-Item -ItemType Directory -Force $ModsRoot | Out-Null
Get-ChildItem "$RepoRoot\my-mods" -Directory | ForEach-Object {
    if (-not (Test-Path (Join-Path $_.FullName 'mod-info.xml'))) {
        "Skipped $($_.Name) (no mod-info.xml, not a complete mod)"
        return
    }
    # Mirror, not merge: delete the deployed copy first, otherwise files removed from the repo (e.g. when a mod is split)
    # stay behind in Documents and keep overriding the game.
    $target = Join-Path $ModsRoot $_.Name
    if (Test-Path $target) { Remove-Item $target -Recurse -Force }
    Copy-Item $_.FullName $ModsRoot -Recurse -Force
    "Deployed $($_.Name) -> $ModsRoot"
}
