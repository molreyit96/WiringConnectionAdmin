import re

AGENT_VERSION = 'self-scan-1.0'
TOKEN_PATTERN = re.compile(r'^[A-Za-z0-9_-]+$')

BATCH_LINES = (
    '<# :',
    '@echo off',
    'setlocal',
    'set "SCAN_FILE=%~f0"',
    'powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ([IO.File]::ReadAllText($env:SCAN_FILE))"',
    'echo.',
    'pause',
    'exit /b',
    '#>',
)

READ_COMPUTER_LINES = (
    'function Read-Computer {',
    '  $cs = Get-CimInstance Win32_ComputerSystem',
    '  $os = Get-CimInstance Win32_OperatingSystem',
    '  $cpus = @(Get-CimInstance Win32_Processor)',
    '  $bios = Get-CimInstance Win32_BIOS',
    '  $gpus = @(Get-CimInstance Win32_VideoController | ForEach-Object { "$($_.Name)".Trim() } | Where-Object { $_ })',
    '  @{',
    '    asset_id = $assetId',
    '    serial_number = "$($bios.SerialNumber)".Trim()',
    '    hostname = $env:COMPUTERNAME',
    '    os_name = "$($os.Caption)".Trim()',
    '    os_version = "$($os.Version)"',
    '    architecture = "$($os.OSArchitecture)"',
    '    processor = "$($cpus[0].Name)".Trim()',
    '    cores = [int](($cpus | Measure-Object -Property NumberOfCores -Sum).Sum)',
    '    threads = [int](($cpus | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum)',
    '    ram_total_mb = [int]($cs.TotalPhysicalMemory / 1MB)',
    '    disks = @(Get-CimInstance Win32_DiskDrive | ForEach-Object { @{ model = "$($_.Model)".Trim(); size_gb = [int][math]::Round($_.Size / 1GB) } })',
    "    gpu = ($gpus -join ', ')",
    '    mac_addresses = @(Get-CimInstance Win32_NetworkAdapterConfiguration -Filter "IPEnabled=True" | ForEach-Object { $_.MACAddress } | Where-Object { $_ })',
    '    agent_version = $agentVersion',
    "    captured_at = (Get-Date).ToUniversalTime().ToString('o')",
    '  }',
    '}',
)

SEND_SCAN_LINES = (
    'function Send-Scan {',
    "  Write-Host 'Wiring Connection - asset self-scan'",
    "  Write-Host 'Reading this computer...'",
    '  try {',
    '    $data = Read-Computer',
    '  } catch {',
    '    Write-Host "Could not read this computer: $($_.Exception.Message)" -ForegroundColor Red',
    '    return',
    '  }',
    '  Write-Host "Serial number: $($data.serial_number)"',
    '  Write-Host "Computer name: $($data.hostname)"',
    '  $json = ConvertTo-Json -InputObject $data -Depth 4',
    "  Write-Host 'Sending...'",
    '  try {',
    '    $headers = @{ Authorization = "Bearer $token" }',
    '    $body = [Text.Encoding]::UTF8.GetBytes($json)',
    "    $result = Invoke-RestMethod -Method Post -Uri $apiUrl -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $body",
    "    Write-Host 'Scan received. The technical sheet was updated.' -ForegroundColor Green",
    '    if ($result.updated_fields) { Write-Host "Updated: $($result.updated_fields -join \', \')" }',
    "    Write-Host 'You can close this window and return to My Assets.'",
    '  } catch {',
    '    $failure = $_',
    '    $message = $failure.Exception.Message',
    '    if ($failure.ErrorDetails -and $failure.ErrorDetails.Message) {',
    '      try { $message = ($failure.ErrorDetails.Message | ConvertFrom-Json).error } catch { $message = $failure.ErrorDetails.Message }',
    '    }',
    '    Write-Host "Scan rejected: $message" -ForegroundColor Red',
    '  }',
    '}',
    '',
    'Send-Scan',
    '',
)


def ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def join_script(*parts):
    lines = []
    for part in parts:
        lines.extend(part)
    return '\r\n'.join(lines).encode('ascii')


def build_scan_script(api_url, token, asset_id):
    if not TOKEN_PATTERN.match(token or ''):
        raise ValueError('Invalid scan token.')
    variables = (
        f'$apiUrl = {ps_quote(api_url)}',
        f'$token = {ps_quote(token)}',
        f'$assetId = {int(asset_id)}',
        f'$agentVersion = {ps_quote(AGENT_VERSION)}',
        '',
    )
    return join_script(BATCH_LINES, variables, READ_COMPUTER_LINES, ('',), SEND_SCAN_LINES)
