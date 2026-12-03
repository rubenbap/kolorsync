# Compara a build PyInstaller com a build Nuitka: tamanho, arranque, memória e CPU parado.
# Corre no GitHub Actions (Windows). O resultado vai para o resumo do job.
param(
    [string]$PyInstaller = "cmp_pyi\Kolorsync.exe",
    [string]$Nuitka = "nuitka_out\Kolorsync.exe"
)
$ErrorActionPreference = "Continue"

function Stop-Kolorsync {
    Get-Process Kolorsync -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
}

function Get-Usage {
    $ps = @(Get-Process Kolorsync -ErrorAction SilentlyContinue)
    if (-not $ps) { return @{ Mem = -1; Cpu = -1; Detail = "" } }
    @{ Mem = [math]::Round(($ps | Measure-Object WorkingSet64 -Sum).Sum / 1MB)
       Cpu = ($ps | Measure-Object CPU -Sum).Sum
       Detail = ($ps | ForEach-Object { "{0} MB (privada {1} MB)" -f [math]::Round($_.WorkingSet64 / 1MB), [math]::Round($_.PrivateMemorySize64 / 1MB) }) -join " + " }
}

$rows = @()
$failed = $false
foreach ($b in @(@{ Name = "PyInstaller"; Path = $PyInstaller }, @{ Name = "Nuitka"; Path = $Nuitka })) {
    $exe = (Resolve-Path $b.Path).Path
    $size = [math]::Round((Get-Item $exe).Length / 1MB, 1)

    # Arranque: a app abre a janela, grava o diagnóstico e fecha sozinha.
    $times = @()
    $diag = $null
    foreach ($i in 1..3) {
        Stop-Kolorsync
        $file = Join-Path $env:RUNNER_TEMP ("diag_{0}_{1}.json" -f $b.Name, $i)
        $env:KOLORSYNC_DIAG = $file
        $sw = [Diagnostics.Stopwatch]::StartNew()
        $proc = Start-Process $exe -PassThru
        $done = $proc.WaitForExit(90000)
        $sw.Stop()
        Remove-Item Env:KOLORSYNC_DIAG
        if ($done -and (Test-Path $file)) {
            $times += [math]::Round($sw.Elapsed.TotalSeconds, 2)
            $diag = Get-Content $file -Raw
        } else {
            $failed = $true
            Write-Host "::error::$($b.Name): a app não arrancou ou não fechou (tentativa $i)"
        }
    }
    Stop-Kolorsync

    # Só no ícone junto ao relógio (como fica durante os jogos): memória e CPU em 10 s parados.
    Start-Process $exe -ArgumentList "--minimized" | Out-Null
    Start-Sleep -Seconds 8
    $a = Get-Usage
    Start-Sleep -Seconds 10
    $c = Get-Usage
    Stop-Kolorsync
    $idleCpu = if ($a.Cpu -ge 0 -and $c.Cpu -ge 0) { [math]::Round(($c.Cpu - $a.Cpu) / 10 * 100, 2) } else { -1 }

    # Com a janela aberta.
    Start-Process $exe | Out-Null
    Start-Sleep -Seconds 10
    $w = Get-Usage
    Stop-Kolorsync

    $rows += [pscustomobject]@{
        Build = $b.Name; SizeMB = $size
        StartFirst = if ($times) { $times[0] } else { "falhou" }
        StartBest = if ($times) { ($times | Measure-Object -Minimum).Minimum } else { "falhou" }
        TrayMB = $c.Mem; TrayCpu = $idleCpu; WindowMB = $w.Mem; Diag = $diag
        TrayDetail = $c.Detail; WindowDetail = $w.Detail
    }
}

$md = @("## PyInstaller vs Nuitka", "",
        "| Build | Tamanho (MB) | Arranque 1.º (s) | Arranque melhor (s) | Memória no tray (MB) | CPU parado no tray (%) | Memória com janela (MB) |",
        "|---|---|---|---|---|---|---|")
foreach ($r in $rows) {
    $md += "| $($r.Build) | $($r.SizeMB) | $($r.StartFirst) | $($r.StartBest) | $($r.TrayMB) | $($r.TrayCpu) | $($r.WindowMB) |"
}
$md += ""
foreach ($r in $rows) {
    $md += "- **$($r.Build)** processos no tray: $($r.TrayDetail); com janela: $($r.WindowDetail)"
    $md += "- **$($r.Build)** diagnóstico: ``$($r.Diag)``"
}
$md -join "`n" | Tee-Object -FilePath $env:GITHUB_STEP_SUMMARY -Append
if ($failed) { exit 1 }
