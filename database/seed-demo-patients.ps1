# Creates the four demo patients through the Patient API (PRD 7.3: never insert patients with SQL).
# Run after the services are up:  docker compose up -d --build
#   .\database\seed-demo-patients.ps1
$ErrorActionPreference = "Stop"
$patient = "http://localhost:5004"

function Wait-PatientService {
    for ($i = 1; $i -le 60; $i++) {
        try {
            $h = Invoke-RestMethod -Uri "$patient/health" -TimeoutSec 2
            if ($h.status -eq "UP") { return }
        } catch { }
        Start-Sleep -Seconds 1
    }
    throw "Patient Service is not UP at $patient"
}

function Api($method, $path, $body) {
    $params = @{ Method = $method; Uri = "$patient$path"; ContentType = "application/json" }
    if ($null -ne $body) { $params.Body = ($body | ConvertTo-Json -Compress) }
    return Invoke-RestMethod @params
}

function Register-Patient($name, $email, $phone, $plan) {
    $body = @{ name = $name; email = $email; phone = $phone; password = "demo1234" }
    if ($plan) { $body.insurance_plan_code = $plan }
    try {
        return Api "POST" "/api/patients/register" $body
    } catch {
        # 409: already registered; log in to retrieve the patient_id
        return Api "POST" "/api/patients/login" @{ email = $email; password = "demo1234" }
    }
}

function Set-Visits($patientId, $target) {
    $profile = Api "GET" "/api/patients/$patientId"
    $visits = [int]$profile.completed_visits
    while ($visits -lt $target) {
        $result = Api "PUT" "/api/patients/$patientId/visits"
        $visits = [int]$result.completed_visits
    }
    return $visits
}

Wait-PatientService

$accounts = @(
    @{ name = "Demo None";     email = "demo.none@medibook.local";  phone = "01000000001"; plan = $null;   visits = 0 },
    @{ name = "Demo Basic";    email = "demo.basic@medibook.local"; phone = "01000000002"; plan = "BASIC"; visits = 0 },
    @{ name = "Demo Gold";     email = "demo.gold@medibook.local";  phone = "01000000003"; plan = "GOLD";  visits = 3 },
    @{ name = "Demo Gold Five"; email = "demo.gold5@medibook.local"; phone = "01000000004"; plan = "GOLD";  visits = 5 }
)

foreach ($a in $accounts) {
    $p = Register-Patient $a.name $a.email $a.phone $a.plan
    $id = $p.patient_id
    $visits = Set-Visits $id $a.visits
    $planText = "none"
    if ($a.plan) { $planText = $a.plan }
    Write-Host ("{0,-26} patient_id={1,-3} plan={2,-5} visits={3}" -f $a.email, $id, $planText, $visits)
}

Write-Host "Demo accounts ready. Password for all: demo1234"
