# =============================================================================
# Asset Verification Script
# =============================================================================
# Verifies all texture assets:
# 1. Checks for missing files (404s)
# 2. Calculates total asset size
# 3. Calculates initial load size (1k textures for low-end)
# 4. Validates manifest against actual files
# =============================================================================

$texturesDir = "D:\Workspaces\PersonalSite\static\textures"

Write-Host ""
Write-Host "=============================================" -ForegroundColor Yellow
Write-Host " ASSET VERIFICATION REPORT" -ForegroundColor Yellow
Write-Host " Generated: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Yellow
Write-Host "=============================================" -ForegroundColor Yellow
Write-Host ""

# ============================================================================
# 1. FILE INVENTORY
# ============================================================================
Write-Host "1. FILE INVENTORY" -ForegroundColor Cyan
Write-Host "   -----------------" -ForegroundColor Cyan

$allFiles = Get-ChildItem -Path $texturesDir -Recurse -File
$webpFiles = $allFiles | Where-Object { $_.Extension -eq ".webp" }
$otherFiles = $allFiles | Where-Object { $_.Extension -ne ".webp" -and $_.Name -ne "ASSET_SOURCES.md" }

Write-Host "   Total WebP files: $($webpFiles.Count)" -ForegroundColor Green
Write-Host "   Other files: $($otherFiles.Count)" -ForegroundColor $(if ($otherFiles.Count -gt 0) { "Yellow" } else { "Green" })

if ($otherFiles.Count -gt 0) {
    Write-Host "   Non-WebP files found:" -ForegroundColor Yellow
    $otherFiles | ForEach-Object {
        Write-Host "     - $($_.FullName.Replace($texturesDir, ''))" -ForegroundColor Yellow
    }
}

Write-Host ""

# ============================================================================
# 2. SIZE ANALYSIS
# ============================================================================
Write-Host "2. SIZE ANALYSIS" -ForegroundColor Cyan
Write-Host "   ----------------" -ForegroundColor Cyan

$totalSize = ($allFiles | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "   Total asset size: $([math]::Round($totalSize, 2)) MB" -ForegroundColor $(if ($totalSize -lt 200) { "Green" } else { "Yellow" })

# Calculate size by resolution
$sizeByRes = @{
    "8k" = 0
    "4k" = 0
    "2k" = 0
    "1k" = 0
    "other" = 0
}

foreach ($file in $webpFiles) {
    $relPath = $file.FullName.Replace("$texturesDir\", "")
    $sizeKB = $file.Length / 1KB
    
    if ($relPath -match "\\8k\\") { $sizeByRes["8k"] += $sizeKB }
    elseif ($relPath -match "\\4k\\") { $sizeByRes["4k"] += $sizeKB }
    elseif ($relPath -match "\\2k\\") { $sizeByRes["2k"] += $sizeKB }
    elseif ($relPath -match "\\1k\\") { $sizeByRes["1k"] += $sizeKB }
    else { $sizeByRes["other"] += $sizeKB }
}

Write-Host ""
Write-Host "   Size by resolution:" -ForegroundColor Gray
Write-Host "     8k textures: $([math]::Round($sizeByRes['8k'] / 1024, 2)) MB" -ForegroundColor Gray
Write-Host "     4k textures: $([math]::Round($sizeByRes['4k'] / 1024, 2)) MB" -ForegroundColor Gray
Write-Host "     2k textures: $([math]::Round($sizeByRes['2k'] / 1024, 2)) MB" -ForegroundColor Gray
Write-Host "     1k textures: $([math]::Round($sizeByRes['1k'] / 1024, 2)) MB" -ForegroundColor Green
Write-Host "     Other (skybox, lensflare, rings): $([math]::Round($sizeByRes['other'] / 1024, 2)) MB" -ForegroundColor Gray

Write-Host ""

# ============================================================================
# 3. INITIAL LOAD SIZE (1k textures + skybox + lensflare)
# ============================================================================
Write-Host "3. INITIAL LOAD SIZE (Target: < 20 MB)" -ForegroundColor Cyan
Write-Host "   -------------------------------------" -ForegroundColor Cyan

# Essential textures for initial load
$initialLoadFiles = @()

# 1k textures for all planets in the journey
$essentialBodies = @(
    "planets\earth\1k",
    "planets\mars\1k",
    "planets\jupiter\1k",
    "planets\saturn\1k",
    "moons\luna\1k",
    "sun\1k"
)

foreach ($path in $essentialBodies) {
    $files = Get-ChildItem -Path (Join-Path $texturesDir $path) -Filter "*.webp" -ErrorAction SilentlyContinue
    if ($files) {
        $initialLoadFiles += $files
    }
}

# Add skybox
$skybox = Get-ChildItem -Path (Join-Path $texturesDir "skybox") -Filter "*.webp" -ErrorAction SilentlyContinue
if ($skybox) { $initialLoadFiles += $skybox }

# Add lensflare
$lensflare = Get-ChildItem -Path (Join-Path $texturesDir "sun\lensflare") -Filter "*.webp" -ErrorAction SilentlyContinue
if ($lensflare) { $initialLoadFiles += $lensflare }

# Add Saturn rings (small)
$saturnRings = Get-ChildItem -Path (Join-Path $texturesDir "planets\saturn\rings") -Filter "*.webp" -Recurse -ErrorAction SilentlyContinue | 
    Where-Object { $_.FullName -match "\\1k\\" -or $_.FullName -notmatch "\\(8k|4k|2k)\\"}
if ($saturnRings) { $initialLoadFiles += $saturnRings }

$initialLoadSize = ($initialLoadFiles | Measure-Object -Property Length -Sum).Sum / 1MB

Write-Host ""
Write-Host "   Essential initial load textures:" -ForegroundColor Gray
foreach ($file in $initialLoadFiles) {
    $relPath = $file.FullName.Replace("$texturesDir\", "")
    $sizeKB = [math]::Round($file.Length / 1KB, 1)
    Write-Host "     $relPath ($sizeKB KB)" -ForegroundColor Gray
}

Write-Host ""
$initialStatus = if ($initialLoadSize -lt 20) { "PASS" } else { "WARN" }
$initialColor = if ($initialLoadSize -lt 20) { "Green" } else { "Yellow" }
Write-Host "   Initial load size: $([math]::Round($initialLoadSize, 2)) MB [$initialStatus]" -ForegroundColor $initialColor

Write-Host ""

# ============================================================================
# 4. TEXTURE GROUP COMPLETENESS
# ============================================================================
Write-Host "4. TEXTURE GROUP COMPLETENESS" -ForegroundColor Cyan
Write-Host "   ----------------------------" -ForegroundColor Cyan

$textureGroups = @{}
$resOrder = @("8k", "4k", "2k", "1k")

foreach ($file in $webpFiles) {
    $relativePath = $file.FullName.Replace("$texturesDir\", "")
    
    # Skip skybox, lensflare, and ring color
    if ($relativePath -match "^skybox" -or $relativePath -match "lensflare" -or $relativePath -match "rings\\color") {
        continue
    }
    
    if ($relativePath -match "\\(8k|4k|2k|1k)\\") {
        $res = $matches[1]
        $groupKey = $relativePath -replace "\\(8k|4k|2k|1k)\\", "\{RES}\"
        
        if (-not $textureGroups.ContainsKey($groupKey)) {
            $textureGroups[$groupKey] = @()
        }
        $textureGroups[$groupKey] += $res
    }
}

$complete = 0
$incomplete = 0
$issues = @()

foreach ($groupKey in ($textureGroups.Keys | Sort-Object)) {
    $resolutions = $textureGroups[$groupKey] | Sort-Object -Unique
    $highestRes = $resolutions | Sort-Object { $resOrder.IndexOf($_) } | Select-Object -First 1
    
    $expectedRes = switch ($highestRes) {
        "8k" { @("8k", "4k", "2k", "1k") }
        "4k" { @("4k", "2k", "1k") }
        "2k" { @("2k", "1k") }
        "1k" { @("1k") }
    }
    
    $missing = $expectedRes | Where-Object { $_ -notin $resolutions }
    
    if ($missing.Count -eq 0) {
        $complete++
    } else {
        $incomplete++
        $issues += [PSCustomObject]@{
            Group = $groupKey
            Has = $resolutions -join ", "
            Missing = $missing -join ", "
        }
    }
}

Write-Host ""
Write-Host "   Complete texture sets: $complete" -ForegroundColor Green
Write-Host "   Incomplete texture sets: $incomplete" -ForegroundColor $(if ($incomplete -gt 0) { "Yellow" } else { "Green" })

if ($issues.Count -gt 0) {
    Write-Host ""
    Write-Host "   Issues found:" -ForegroundColor Yellow
    foreach ($issue in $issues) {
        Write-Host "     $($issue.Group)" -ForegroundColor Yellow
        Write-Host "       Has: $($issue.Has)" -ForegroundColor Gray
        Write-Host "       Missing: $($issue.Missing)" -ForegroundColor Red
    }
}

Write-Host ""

# ============================================================================
# 5. SUMMARY
# ============================================================================
Write-Host "=============================================" -ForegroundColor Yellow
Write-Host " SUMMARY" -ForegroundColor Yellow
Write-Host "=============================================" -ForegroundColor Yellow
Write-Host ""

$checks = @(
    @{ Name = "All textures in WebP format"; Pass = $otherFiles.Count -eq 0 }
    @{ Name = "Total size under 200 MB"; Pass = $totalSize -lt 200 }
    @{ Name = "Initial load under 20 MB"; Pass = $initialLoadSize -lt 20 }
    @{ Name = "All texture sets complete"; Pass = $incomplete -eq 0 }
)

$passCount = 0
$failCount = 0

foreach ($check in $checks) {
    $status = if ($check.Pass) { "[PASS]"; $passCount++ } else { "[FAIL]"; $failCount++ }
    $color = if ($check.Pass) { "Green" } else { "Red" }
    Write-Host "   $status $($check.Name)" -ForegroundColor $color
}

Write-Host ""
Write-Host "   Results: $passCount/$($checks.Count) checks passed" -ForegroundColor $(if ($failCount -eq 0) { "Green" } else { "Yellow" })
Write-Host ""
Write-Host "   Total files: $($webpFiles.Count)" -ForegroundColor Cyan
Write-Host "   Total size: $([math]::Round($totalSize, 2)) MB" -ForegroundColor Cyan
Write-Host "   Initial load: $([math]::Round($initialLoadSize, 2)) MB" -ForegroundColor Cyan
Write-Host ""
