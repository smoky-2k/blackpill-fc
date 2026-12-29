<#
.SYNOPSIS
  FCF411QUAD software test suite (Windows 11, no WSL). Exits non-zero on any failure.

.DESCRIPTION
  1  Firmware build (MSYS2 + xPack + Ninja), 0 errors / 0 warnings, .hex present, memory use
  2  Pin audit            (target.h / target.c against the hardware table)
  3  ELF audit            (timerHardware, SystemCoreClock, PLLCFGR, USB clock, I2C device registry)
  4  Unit tests           (Cygwin, -DTOOLCHAIN=none, ninja check)
  5  SITL CLI test        (Cygwin SITL, TCP 5760, both CLI files except 'save', read-back;
                          SITL is not FCF411QUAD: proves CLI syntax/storage, not board pins)
  6  iBUS parser tests    (src/main/rx/ibus.c compiled unchanged, Cygwin gcc; port mode RX-only)
  6b QMC5883P driver     (backported drivers/compass/compass_qmc5883p.c vs a register-level chip model)
  7  cppcheck             (target folder + backported QMC5883P driver)
  8  Mutation proof       (scratch worktree: M1/M2 swap + HSE 8 MHz build must fail tests 2 and 3;
                          4 text mutants must fail test 2 with the expected message)

  Requirements: C:\msys64 with fstab mount "C:/drone /drone", xPack in C:\drone\xpack,
  C:\cygwin64 (cmake ruby rubygems+getoptlong ninja gcc-g++), py -3 with pyelftools, cppcheck.

.PARAMETER Quick
  Reuse the existing firmware build folder instead of a clean build (warning count then only
  covers files that were recompiled).
#>
param([switch]$Quick)

# 'Continue': under Windows PowerShell 5.1, stderr from native tools (git progress, cmake) would
# otherwise become terminating errors. Every step checks exit codes explicitly instead.
$ErrorActionPreference = 'Continue'
$env:PYTHONDONTWRITEBYTECODE = '1'

$Repo      = (Resolve-Path "$PSScriptRoot\..\..").Path            # C:\drone\inav
$Tools     = $PSScriptRoot
$Msys      = 'C:\msys64\usr\bin\bash.exe'
$Cyg       = 'C:\cygwin64\bin\bash.exe'
$CygBin    = 'C:\cygwin64\bin'
$Cppcheck  = 'C:\Program Files\Cppcheck\cppcheck.exe'
$FwBuild   = 'C:\drone\build-fcf411quad'                           # MSYS2 only
$MutTree   = 'C:\drone\scratch\inav-mut'                           # git worktree for the mutant
$MutBuild  = 'C:\drone\scratch\build-mut'                          # MSYS2 only
$SitlExe   = 'C:\drone\build-cygwin-sitl\bin\SITL.elf.exe'         # Cygwin only
$LogDir    = 'C:\drone\test-logs\' + (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Force $LogDir | Out-Null

function To-Msys([string]$p) { '/drone' + ($p.Substring('C:\drone'.Length) -replace '\\', '/') }
function To-Cyg([string]$p)  { '/cygdrive/c' + ($p.Substring(2) -replace '\\', '/') }

$results = [System.Collections.Generic.List[object]]::new()
function Step([string]$id, [string]$name, [scriptblock]$body) {
    Write-Host ""
    Write-Host "===== [$id] $name =====" -ForegroundColor Cyan
    $log = Join-Path $LogDir ("{0}_{1}.log" -f $id, ($name -replace '[^A-Za-z0-9]+', '_'))
    $t = Get-Date
    try {
        $verdict = & $body 2>&1 | Tee-Object -FilePath $log | ForEach-Object { Write-Host $_; $_ } | Select-Object -Last 1
        if ($verdict -isnot [string] -or $verdict -notin 'PASS', 'FAIL') { $verdict = 'FAIL' }
    } catch {
        Write-Host "EXCEPTION: $_" -ForegroundColor Red
        Add-Content $log "EXCEPTION: $_"
        $verdict = 'FAIL'
    }
    $color = @{ 'PASS' = 'Green'; 'FAIL' = 'Red' }[$verdict]
    Write-Host ("[{0}] {1}: {2} ({3:n0} s)" -f $id, $name, $verdict, ((Get-Date) - $t).TotalSeconds) -ForegroundColor $color
    $results.Add([pscustomobject]@{ Id = $id; Test = $name; Result = $verdict; Log = $log })
}

function Invoke-Msys([string]$cmd) {
    $env:MSYSTEM = 'MSYS'; $env:MSYS2_PATH_TYPE = 'minimal'; $env:CHERE_INVOKING = '1'
    & $Msys -lc $cmd
    $code = $LASTEXITCODE
    Remove-Item Env:MSYSTEM, Env:MSYS2_PATH_TYPE, Env:CHERE_INVOKING -ErrorAction SilentlyContinue
    return $code
}
function Invoke-Cyg([string]$cmd) { & $Cyg -lc $cmd; return $LASTEXITCODE }
function Verdict([bool]$ok) { if ($ok) { 'PASS' } else { 'FAIL' } }

$build = To-Msys "$Tools\msys2_build.sh"
$elf   = "$FwBuild\bin\FCF411QUAD.elf"

# ---------------------------------------------------------------------------------------------
Step 1 'Firmware build' {
    if (-not $Quick -and (Test-Path $FwBuild)) { Remove-Item -Recurse -Force $FwBuild }
    $out = Invoke-Msys "SRC_DIR=/drone/inav BUILD_DIR=$(To-Msys $FwBuild) bash $build FCF411QUAD 2>&1"
    $code = $out[-1]; $lines = $out[0..($out.Count - 2)]
    $lines | Where-Object { $_ -cmatch 'warning:|error:|Memory region|FLASH|RAM:|FAILED' }
    $warn = @($lines | Where-Object { $_ -cmatch 'warning:' }).Count
    $err  = @($lines | Where-Object { $_ -cmatch 'error:|FAILED' }).Count
    $hex  = Get-ChildItem "$FwBuild\*FCF411QUAD.hex" -ErrorAction SilentlyContinue
    "ninja exit $code, errors $err, warnings $warn, hex: $(if ($hex) { "$($hex.Name) ($($hex.Length) bytes)" } else { 'MISSING' })"
    Verdict ($code -eq 0 -and $err -eq 0 -and $warn -eq 0 -and $hex)
}

Step 2 'Pin audit' {
    py -3 "$Tools\pin_audit.py" "$Repo\src\main\target\FCF411QUAD"
    Verdict ($LASTEXITCODE -eq 0)
}

Step 3 'ELF audit' {
    py -3 "$Tools\elf_audit.py" $elf
    Verdict ($LASTEXITCODE -eq 0)
}

Step 4 'Unit tests (Cygwin)' {
    $code = Invoke-Cyg "bash $(To-Cyg "$Tools\cygwin_unit_tests.sh") 2>&1"
    $code[0..($code.Count - 2)] | Select-Object -Last 8
    Verdict ($code[-1] -eq 0)
}

Step 5 'SITL CLI test (Cygwin)' {
    $code = Invoke-Cyg "bash $(To-Cyg "$Tools\cygwin_sitl_build.sh") 2>&1"
    $code[0..($code.Count - 2)] | Select-Object -Last 3
    if ($code[-1] -ne 0) { 'SITL build failed'; return 'FAIL' }
    py -3 "$Tools\sitl_cli_test.py" $SitlExe $CygBin 'C:\drone\scratch\sitl'
    Verdict ($LASTEXITCODE -eq 0)
}

Step 6 'iBUS parser tests' {
    $code = Invoke-Cyg "bash $(To-Cyg "$Tools\ibus_test\run_ibus_test.sh") 2>&1"
    $code[0..($code.Count - 2)]
    Verdict ($code[-1] -eq 0)
}

Step '6b' 'QMC5883P driver tests' {
    $code = Invoke-Cyg "bash $(To-Cyg "$Tools\qmc5883p_test\run_qmc5883p_test.sh") 2>&1"
    $code[0..($code.Count - 2)]
    Verdict ($code[-1] -eq 0)
}

Step 7 'cppcheck' {
    py -3 "$Tools\run_cppcheck.py" $Cppcheck "$Repo\src\main\target\FCF411QUAD" "$Repo\src\main\drivers\compass\compass_qmc5883p.c"
    Verdict ($LASTEXITCODE -eq 0)
}

Step 8 'Mutation proof (tests 2+3 must fail)' {
    $mutDir = "$MutTree\src\main\target\FCF411QUAD"
    $goodDir = "$Repo\src\main\target\FCF411QUAD"
    $ok = $true

    # Fresh worktree at the current commit. --relative-paths: an absolute "gitdir: C:/..." pointer is
    # misread by INAV's cmake/GetGitRevisionDescription.cmake under MSYS2 (needs git >= 2.48).
    if ((Test-Path "$MutTree\.git") -and ((Get-Content "$MutTree\.git") -notmatch '^gitdir: \.\.')) {
        git -C $Repo worktree remove --force $MutTree 2>&1
        if ($LASTEXITCODE -ne 0) { 'git worktree remove failed'; return 'FAIL' }
    }
    if (-not (Test-Path "$MutTree\.git")) {
        git -C $Repo worktree add --relative-paths --detach $MutTree HEAD 2>&1
        if ($LASTEXITCODE -ne 0) { 'git worktree add failed'; return 'FAIL' }
    }
    "worktree pointer: $(Get-Content "$MutTree\.git")"
    $head = git -C $Repo rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { 'git rev-parse failed'; return 'FAIL' }
    # -f: the scratch worktree still holds the previous run's mutants; discard them
    git -C $MutTree checkout -q -f --detach $head 2>&1
    if ($LASTEXITCODE -ne 0) { 'git checkout in worktree failed'; return 'FAIL' }
    git -C $MutTree reset -q --hard 2>&1
    if ($LASTEXITCODE -ne 0) { 'git reset in worktree failed'; return 'FAIL' }

    # Text-only mutants: the pin audit alone must reject each with the named problem.
    $textMutants = [ordered]@{
        'no_beeper_inverted' = 'target.h missing #define BEEPER_INVERTED'
        'led_inverted'       = 'unexpected #define LED0_INVERTED'
        'spi2'               = 'unexpected #define USE_SPI_DEVICE_2'
        'dshot'              = 'config.c selects PWM_TYPE_DSHOT'
    }
    foreach ($m in $textMutants.Keys) {
        py -3 "$Tools\mutate_swap_motors.py" $m $goodDir $mutDir
        if ($LASTEXITCODE -ne 0) { return 'FAIL' }
        $pa = py -3 "$Tools\pin_audit.py" $mutDir; $code = $LASTEXITCODE
        $hit = [bool]($pa -match [regex]::Escape($textMutants[$m]))
        $pa | Select-String '^FAIL'
        "  mutant $m -> pin audit exit $code, expected message found: $hit"
        if ($code -eq 0 -or -not $hit) { $ok = $false }
    }

    # Built mutant: motor pins swapped and crystal 8 MHz. Both audits must report both mistakes.
    py -3 "$Tools\mutate_swap_motors.py" build $goodDir $mutDir
    if ($LASTEXITCODE -ne 0) { return 'FAIL' }

    '--- pin audit on build mutant (expected: FAIL)'
    $pa = py -3 "$Tools\pin_audit.py" $mutDir; $paCode = $LASTEXITCODE
    $pa | Select-String '^FAIL'
    $paOk = ($paCode -ne 0) -and ($pa -match 'M1 is TIM3 CH3 PB1') -and ($pa -match 'M2 is TIM3 CH4 PB0') `
            -and ($pa -match 'HSE_MHZ is 8, expected 25')

    '--- build mutant firmware'
    $out = Invoke-Msys "SRC_DIR=$(To-Msys $MutTree) BUILD_DIR=$(To-Msys $MutBuild) bash $build FCF411QUAD 2>&1"
    if ($out[-1] -ne 0) { $out | Select-Object -Last 15; 'mutant build failed'; return 'FAIL' }

    '--- ELF audit on build mutant (expected: FAIL)'
    $ea = py -3 "$Tools\elf_audit.py" "$MutBuild\bin\FCF411QUAD.elf"; $eaCode = $LASTEXITCODE
    $ea | Select-String '^FAIL|PLLCFGR|\] M[12]'
    $eaOk = ($eaCode -ne 0) -and ($ea -match 'M1 pin is PB1, expected PB0') -and ($ea -match 'M2 pin is PB0, expected PB1') `
            -and ($ea -match 'PLLCFGR 0x04403019 for HSE 25 MHz not found') -and ($ea -match 'another crystal present: .*HSE 8 MHz')

    "text mutants all rejected: $ok; pin audit caught swap + crystal: $paOk; ELF audit caught swap + crystal: $eaOk"
    Verdict ($ok -and $paOk -and $eaOk)
}

# ---------------------------------------------------------------------------------------------
Write-Host ""
Write-Host "===== Summary =====" -ForegroundColor Cyan
$results | Format-Table Id, Test, Result -AutoSize | Out-String | Write-Host
Write-Host "Logs: $LogDir"
$failed = @($results | Where-Object { $_.Result -eq 'FAIL' }).Count
if ($failed) { Write-Host "$failed test(s) FAILED" -ForegroundColor Red; exit 1 }
Write-Host "All tests passed" -ForegroundColor Green
exit 0
