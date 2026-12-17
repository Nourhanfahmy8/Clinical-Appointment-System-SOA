# database/reset-db.ps1
# Owner: O2 - resets clinic_system to a fresh, seeded state and checks it.
#
#   .\database\reset-db.ps1              full reset + verification
#   .\database\reset-db.ps1 -VerifyOnly  verification only (nothing is erased)
#
# Exit code 0 = the database reproduces the demo, 1 = something is wrong.
param([switch]$VerifyOnly)

Set-Location (Join-Path $PSScriptRoot "..")     # always run from the repo root

# --- 1. reset -------------------------------------------------------
if (-not $VerifyOnly) {
    Write-Host "[1/3] erasing the old database volume" -ForegroundColor Cyan
    docker compose down -v

    Write-Host "[2/3] starting MySQL - schema.sql + sample_data.sql run on the empty database" -ForegroundColor Cyan
    docker compose up -d db
}

# --- 2. wait until MySQL answers -------------------------------------
Write-Host "[3/3] waiting for MySQL" -ForegroundColor Cyan
$cid = (docker compose ps -q db)
if (-not $cid) { Write-Host "no db container - is Docker Desktop running?" -ForegroundColor Red; exit 1 }
$cid = $cid.Trim()

# Docker's own healthcheck reports "healthy" only after MySQL has finished
# running schema.sql, sample_data.sql and the grant script. First boot on a
# fresh volume takes about 3-4 minutes (InnoDB init + temp server shutdown).
$up = $false
for ($i = 1; $i -le 120; $i++) {
    $h = docker inspect --format "{{.State.Health.Status}}" $cid 2>$null
    if ("$h".Trim() -eq "healthy") { $up = $true; break }
    if ($i % 10 -eq 0) {
        Write-Host ("       ... still '" + "$h".Trim() + "' after " + ($i * 5) + "s") -ForegroundColor DarkGray
    }
    Start-Sleep -Seconds 5
}
if (-not $up) { Write-Host "MySQL did not come up within 10 minutes" -ForegroundColor Red; exit 1 }

# --- 3. verify the seeded data ---------------------------------------
$want = [ordered]@{
    tables      = 7
    doctors     = 5
    slots       = 20
    today_slots = 10
    plans       = 3
    clinic_user = 1
}
$query = [ordered]@{
    tables      = "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='clinic_system'"
    doctors     = "SELECT COUNT(*) FROM clinic_system.doctors"
    slots       = "SELECT COUNT(*) FROM clinic_system.slots"
    today_slots = "SELECT COUNT(*) FROM clinic_system.slots WHERE slot_date = CURDATE()"
    plans       = "SELECT COUNT(*) FROM clinic_system.insurance_plans"
    clinic_user = "SELECT COUNT(DISTINCT user) FROM mysql.user WHERE user='clinic_user'"
}

$bad = 0
foreach ($k in $want.Keys) {
    $n = [int](docker exec -e MYSQL_PWD=rootpw $cid mysql -uroot -B -N -e $query[$k])
    if ($n -eq $want[$k]) {
        Write-Host ("  PASS  {0,-11} {1,3}  (expected {2,3})" -f $k, $n, $want[$k]) -ForegroundColor Green
    } else {
        Write-Host ("  FAIL  {0,-11} {1,3}  (expected {2,3})" -f $k, $n, $want[$k]) -ForegroundColor Red
        $bad++
    }
}

# --- 4. verdict ------------------------------------------------------
if ($bad -gt 0) {
    Write-Host "RESET FAILED - $bad check(s) wrong" -ForegroundColor Red
    exit 1
}
Write-Host "RESET OK - a fresh clone reproduces the demo" -ForegroundColor Green
