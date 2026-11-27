# Compiles the mod with Windhawk's own compiler and the flags Windhawk's extension uses.
# Writes the compiled DLL to build\.
#
#   pwsh -NoProfile -File tools\build.ps1                    # installable build (id local@start-orb)
#   pwsh -NoProfile -File tools\build.ps1 -ModId start-orb   # the plain id, as Windhawk itself builds it
#
# The version and the extra link libraries are read from the source's own header lines
# (@version, @compilerOptions). Prints the compiler's messages, then one line:
#   OK <dll> version=<v> id=<id> warnings=<n> seconds=<s>     exit 0
#   FAILED ...                                                 exit 1
# The bar for an installable build is 0 errors and 0 warnings.
param(
    [string] $ModId = 'local@start-orb',
    [string] $SourcePath,
    [string] $OutPath
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $SourcePath) { $SourcePath = Join-Path $root 'mod\start-orb.wh.cpp' }
if (-not $OutPath) { $OutPath = Join-Path $root 'build\start-orb.dll' }

try {
    $windhawk = 'C:\Program Files\Windhawk'
    $compiler = Join-Path $windhawk 'Compiler\bin\clang++.exe'
    if (-not (Test-Path -LiteralPath $compiler)) { throw "Windhawk's compiler was not found at $compiler" }
    $lib = Get-ChildItem -LiteralPath (Join-Path $windhawk 'Engine') -Directory |
        Sort-Object { [version]$_.Name } -Descending |
        ForEach-Object { Join-Path $_.FullName '64\windhawk.lib' } |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $lib) { throw "windhawk.lib was not found under $windhawk\Engine" }

    $header = Get-Content -LiteralPath $SourcePath -TotalCount 40
    $version = ($header | Select-String -Pattern '^//\s*@version\s+(\S+)').Matches[0].Groups[1].Value
    $libsLine = $header | Select-String -Pattern '^//\s*@compilerOptions\s+(.+)$'
    $libs = if ($libsLine) { $libsLine.Matches[0].Groups[1].Value.Trim() -split '\s+' } else { @() }
    if (-not $version) { throw "No @version line in $SourcePath" }

    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $OutPath) | Out-Null
    $arguments = @(
        '-std=c++23', '-O2', '-shared', '-DUNICODE', '-D_UNICODE',
        '-DWINVER=0x0A00', '-D_WIN32_WINNT=0x0A00', '-D_WIN32_IE=0x0A00', '-DNTDDI_VERSION=0x0A000008',
        '-D__USE_MINGW_ANSI_STDIO=0', '-DWH_MOD',
        "-DWH_MOD_ID=L`"$ModId`"", "-DWH_MOD_VERSION=L`"$version`"",
        ($lib -replace '\\', '/'),
        '-x', 'c++', '-', '-include', 'windhawk_api.h',
        '-target', 'x86_64-w64-mingw32', '-Wl,--export-all-symbols',
        '-o', ($OutPath -replace '\\', '/')
    ) + $libs + @('-Wall', '-Wextra')

    # The source goes in on standard input, byte for byte, from the compiler's own folder: that is
    # how Windhawk runs it, and how every build of this mod was made.
    $start = [System.Diagnostics.ProcessStartInfo]::new($compiler)
    $start.WorkingDirectory = Join-Path $windhawk 'Compiler'
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    foreach ($argument in $arguments) { $start.ArgumentList.Add($argument) }

    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    $process = [System.Diagnostics.Process]::Start($start)
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    $bytes = [System.IO.File]::ReadAllBytes($SourcePath)
    $process.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length)
    $process.StandardInput.Close()
    $process.WaitForExit()
    $messages = ($stdout.Result + $stderr.Result).Trim()
    if ($messages) { $messages }

    $warnings = ([regex]::Matches($messages, '(?m): warning:')).Count
    $seconds = [math]::Round($clock.Elapsed.TotalSeconds)
    if ($process.ExitCode -ne 0) { throw "compiler exit code $($process.ExitCode)" }
    if (-not (Test-Path -LiteralPath $OutPath)) { throw 'the compiler reported success but wrote no DLL' }
    "OK $OutPath version=$version id=$ModId warnings=$warnings seconds=$seconds"
} catch {
    "FAILED $($_.Exception.Message)"
    exit 1
}
