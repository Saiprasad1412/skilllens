$ErrorActionPreference = "Stop"
. .\local.ps1
$dir = "$PWD\.local\recovery"
if (!(Test-Path $dir)) { New-Item -ItemType Directory $dir | Out-Null }
if ((Get-Item $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected mailbox link" }
$user = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = [Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true, $false)
$acl.SetOwner($user)
$acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($user,"FullControl","ContainerInherit,ObjectInherit","None","Allow"))
[IO.FileSystemAclExtensions]::SetAccessControl([IO.DirectoryInfo]::new($dir), $acl)
$env:SKILLLENS_DEV_RECOVERY = "1"
