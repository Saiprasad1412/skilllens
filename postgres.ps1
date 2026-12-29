. .\local.ps1
$ErrorActionPreference='Stop'
$bin="$PWD\.local\pg\node_modules\@embedded-postgres\windows-x64\native\bin"
if (!(Test-Path "$bin\initdb.exe")) {
    npm.cmd install --prefix .local/pg --ignore-scripts --no-audit --no-fund @embedded-postgres/windows-x64@17.12.0-beta.19
}
if (!(Test-Path .local/pgpass)) {
    [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32)) | Set-Content .local/pgpass -Encoding ascii
}
if (!(Test-Path .local/db/PG_VERSION)) {
    & "$bin\initdb.exe" -D .local/db -U skilladmin --pwfile=.local/pgpass --auth=scram-sha-256 --locale=C --encoding=UTF8
    if($LASTEXITCODE){throw "Database initialization failed"}
}
& "$bin\postgres.exe" -D .local/db -h 127.0.0.1 -p 55432 -c log_statement=none -c log_min_error_statement=panic
