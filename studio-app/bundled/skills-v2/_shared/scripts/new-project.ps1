# Bản Windows của new-project.sh (không cần Git Bash).
# Dùng:  powershell -ExecutionPolicy Bypass -File new-project.ps1 <skill> <slug> [-Theme <tên>] [-Kit <thư-mục-editkit>] [-Dest <thư-mục-đích>]
#        ... <skill> -Theme list     liệt kê bảng màu của skill
param(
  [Parameter(Mandatory = $true, Position = 0)][string]$Skill,
  [Parameter(Position = 1)][string]$Slug = "",
  [string]$Theme = "",
  [string]$Kit = "",
  [string]$Dest = ""
)
$ErrorActionPreference = "Stop"
$Here = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path   # skills-v2
$Repo = (Resolve-Path (Join-Path $Here "..")).Path              # vidskill
$Root = (Resolve-Path (Join-Path $Repo "..")).Path
if ($env:VIDSKILL_ROOT) { $Root = $env:VIDSKILL_ROOT }
if (-not $Kit) {
  # editkit (bundled/runtime) truoc; herk-edit-kit chi la fallback bo cuc dev cu.
  foreach ($cand in @((Join-Path $Root "editkit"), (Join-Path $Repo "editkit"), (Join-Path $Root "herk-edit-kit"))) {
    if (Test-Path (Join-Path $cand "examples\starter\meta.json")) { $Kit = $cand; break }
  }
  if (-not $Kit) { $Kit = Join-Path $Root "editkit" }
}
$Out = Join-Path $Root "output"
$ThemeDir = Join-Path $Here "$Skill\themes"

function Get-Themes { if (Test-Path $ThemeDir) { (Get-ChildItem $ThemeDir -Filter *.css).BaseName } else { @() } }

if ($Theme -eq "list") { Get-Themes; exit 0 }
if (-not $Slug) { throw "Thiếu slug" }
$Template = Join-Path $Here "$Skill\template\index.html"
$Story = Join-Path $Here "$Skill\template\storyboard.json"
$InputTable = Join-Path $Here "$Skill\template\INPUT.md"
if (-not (Test-Path $Template) -and -not (Test-Path $Story) -and -not (Test-Path $InputTable)) { throw "Không có template cho $Skill" }
# App truyen dich qua env (tranh loi quoting cua cmd/bat) - env uu tien hon tham so.
if ($env:VIDSKILL_PROJECT_DEST) { $Dest = $env:VIDSKILL_PROJECT_DEST }
# Chuan hoa $Dest: bo ngoac kep boc ngoai, bo prefix \\?\, bo \ o cuoi.
if ($Dest) {
  $Dest = $Dest.Trim().Trim('"')
  if ($Dest.StartsWith("\\?\UNC\")) { $Dest = "\" + $Dest.Substring(8) }
  elseif ($Dest.StartsWith("\\?\")) { $Dest = $Dest.Substring(4) }
  $Dest = $Dest.TrimEnd('\')
  if ($Dest -match '^[A-Za-z]:$') { $Dest = $Dest + '\' }
}
if (-not $Dest) { $Dest = Join-Path $Out $Slug }
if (Test-Path $Dest) { throw "$Dest đã tồn tại" }
if ($Theme) {
  $ThemeFile = Join-Path $ThemeDir "$Theme.css"
  if (-not (Test-Path $ThemeFile)) { throw "Không có màu '$Theme' cho $Skill. Có: $((Get-Themes) -join ', ')" }
}

New-Item -ItemType Directory -Force -Path (Join-Path $Dest "assets\fonts"), $Out | Out-Null
if (Test-Path $Template) { Copy-Item $Template (Join-Path $Dest "index.html") }
if (Test-Path $Story) { Copy-Item $Story (Join-Path $Dest "storyboard.json") }
if (Test-Path $InputTable) { Copy-Item $InputTable (Join-Path $Dest "INPUT.md"); New-Item -ItemType Directory -Force -Path (Join-Path $Dest "assets\img") | Out-Null }
Copy-Item (Join-Path $Here "_shared\gsap.min.js") (Join-Path $Dest "assets")
Copy-Item (Join-Path $Here "_shared\fonts\*.ttf") (Join-Path $Dest "assets\fonts")
Copy-Item (Join-Path $Here "_shared\audio\*.wav") (Join-Path $Dest "assets")
Copy-Item (Join-Path $Kit "examples\starter\meta.json") $Dest
Copy-Item (Join-Path $Kit "examples\starter\hyperframes.json") $Dest
$AssetSpec = Join-Path $Here "$Skill\template\assets.json"
if (Test-Path $AssetSpec) { Copy-Item $AssetSpec (Join-Path $Dest "assets.json") }

if ($Theme) {
  $utf8 = New-Object System.Text.UTF8Encoding($false)
  $css = [IO.File]::ReadAllText($ThemeFile, $utf8).Trim()
  $idx = Join-Path $Dest "index.html"
  $html = [IO.File]::ReadAllText($idx, $utf8)
  $html = $html.Replace("</head>", "<style id=`"theme`">$css</style></head>")
  [IO.File]::WriteAllText($idx, $html, $utf8)
  Write-Host "Đã áp dụng màu: $Theme"
}

Write-Host "Đã tạo $Dest"
Write-Host "Lint  : cd `"$Kit`"; npx hyperframes lint `"$Dest`""
Write-Host "Render: cd `"$Kit`"; npx hyperframes render `"$Dest`" --output `"$Out\$Slug\$Slug.mp4`""
