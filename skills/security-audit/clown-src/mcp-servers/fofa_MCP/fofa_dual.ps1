# FOFA 三账号 helper（主号 → backup → backup2，限流切下一个）
# 凭证从环境变量或同目录 .env 读取（FOFA_EMAIL / FOFA_KEY 等），禁止硬编码。
$script:FOFA_EXHAUSTED = @()

function Get-FofaDotEnv {
  $envPath = Join-Path $PSScriptRoot ".env"
  $map = @{}
  if (-not (Test-Path $envPath)) { return $map }
  foreach ($rawLine in (Get-Content -Path $envPath -Encoding UTF8)) {
    $line = $rawLine.Trim()
    if (-not $line -or $line.StartsWith("#")) { continue }
    $idx = $line.IndexOf("=")
    if ($idx -le 0) { continue }
    $k = $line.Substring(0, $idx).Trim()
    $v = $line.Substring($idx + 1).Trim().Trim('"').Trim("'")
    if ($k) { $map[$k] = $v }
  }
  return $map
}

function Get-FofaSetting {
  param([string[]]$Names, [hashtable]$DotEnv)
  foreach ($n in $Names) {
    $val = [Environment]::GetEnvironmentVariable($n)
    if (-not [string]::IsNullOrWhiteSpace($val)) { return $val.Trim() }
    if ($DotEnv.ContainsKey($n) -and -not [string]::IsNullOrWhiteSpace($DotEnv[$n])) {
      return $DotEnv[$n].Trim()
    }
  }
  return ""
}

function Get-FofaAccounts {
  $dotEnv = Get-FofaDotEnv
  $candidates = @(
    [pscustomobject]@{
      name  = "primary"
      email = Get-FofaSetting @("FOFA_EMAIL") $dotEnv
      key   = Get-FofaSetting @("FOFA_KEY", "FOFA_API_KEY") $dotEnv
    },
    [pscustomobject]@{
      name  = "backup"
      email = Get-FofaSetting @("FOFA_EMAIL_BACKUP") $dotEnv
      key   = Get-FofaSetting @("FOFA_KEY_BACKUP", "FOFA_API_KEY_BACKUP") $dotEnv
    },
    [pscustomobject]@{
      name  = "backup2"
      email = Get-FofaSetting @("FOFA_EMAIL_BACKUP2") $dotEnv
      key   = Get-FofaSetting @("FOFA_KEY_BACKUP2", "FOFA_API_KEY_BACKUP2") $dotEnv
    }
  )
  $valid = @($candidates | Where-Object { -not [string]::IsNullOrWhiteSpace($_.key) })
  if ($valid.Count -eq 0) {
    throw "No FOFA API key configured. Set FOFA_KEY (and optional FOFA_EMAIL / *_BACKUP / *_BACKUP2) in env or .env."
  }
  $live = @($valid | Where-Object { $script:FOFA_EXHAUSTED -notcontains $_.name })
  $dead = @($valid | Where-Object { $script:FOFA_EXHAUSTED -contains $_.name })
  return $live + $dead
}

function Invoke-FofaSearch {
  param(
    [Parameter(Mandatory=$true)][string]$Query,
    [int]$Size = 100,
    [string]$Fields = "host,ip,port,title,server"
  )
  $q64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Query))
  $q64Esc = [Uri]::EscapeDataString($q64)
  $fieldsEsc = [Uri]::EscapeDataString($Fields)
  $accounts = Get-FofaAccounts
  $lastErr = $null

  foreach ($acc in $accounts) {
    $params = @("key=$([Uri]::EscapeDataString($acc.key))", "qbase64=$q64Esc", "size=$Size", "fields=$fieldsEsc")
    if (-not [string]::IsNullOrWhiteSpace($acc.email)) {
      $params = @("email=$([Uri]::EscapeDataString($acc.email))") + $params
    }
    $uri = "https://fofa.info/api/v1/search/all?" + ($params -join "&")
    try {
      $r = Invoke-WebRequest -Uri $uri -UseBasicParsing -TimeoutSec 30
      $j = $r.Content | ConvertFrom-Json
      if ($j.error -eq $true) {
        $em = [string]$j.errmsg
        if ($em -match "820041|频繁|上限|F点" -or $r.StatusCode -eq 429) {
          if ($script:FOFA_EXHAUSTED -notcontains $acc.name) { $script:FOFA_EXHAUSTED += $acc.name }
          $lastErr = "FOFA rate limit on $($acc.name): $em"
          continue
        }
      }
      return [pscustomobject]@{ account=$acc.name; data=$j; query=$Query }
    } catch {
      $msg = $_.Exception.Message -replace 'key=[^&\s]+', 'key=[REDACTED]' -replace 'email=[^&\s]+', 'email=[REDACTED]'
      $lastErr = $msg
      if ($msg -match "429|Too Many") {
        if ($script:FOFA_EXHAUSTED -notcontains $acc.name) { $script:FOFA_EXHAUSTED += $acc.name }
        continue
      }
    }
  }
  if ($lastErr) { throw "FOFA all accounts failed: $lastErr" }
  throw "FOFA all accounts failed/rate-limited"
}
