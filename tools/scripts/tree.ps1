function Get-Tree {
    param (
        # [Parameter(Mandatory=$true, Position=0)]
        [string]$Path = '.'
    )
    $indentation = 0
    function Get-ChildItemsRecursively {
        param (
            [Parameter(Mandatory=$true, Position=0)]
            [string]$Path
        )
        $indentation++
        $items = @(Get-ChildItem -Path $Path -Force)
        $index = 1
        foreach ($item in $items) {
            if($index -eq $items.Length){
                $mid = '└──'
            }else{
                $mid = '├──'
            }
            $prefix = '│  ' * ($indentation-1) + $mid
            if ($item.PSIsContainer) {
                Write-Host "$prefix $($item.Name)" -ForegroundColor Blue
                Get-ChildItemsRecursively -Path $item.FullName
            }
            else {
                Write-Host "$prefix $($item.Name)" -ForegroundColor Green
            }
            $index++
        }
        $indentation--
    }
    Write-Host $Path
    Get-ChildItemsRecursively -Path $Path
}

function Get-Link {
    param (
        [Parameter(Mandatory=$true, Position=0)]
        [string]$Path
    )
    $wshell = New-Object -ComObject WScript.Shell
    return $wshell.CreateShortcut("$Path")
}

function Convert-FromBase64{
    param(
        [string]$StrOrPath
    )
    if(Test-Path $StrOrPath -Type Leaf){
        $content = Get-Content $StrOrPath
    }else{
        $content = $StrOrPath
    }
    $content = $content.Replace("`r","").Replace("`n", "")
    [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($content))
}

function Convert-ToBase64 {
    param (
        [string]$StrOrPath,
        [int]$MaxLengthPerLine=0
    )
    if(Test-Path $StrOrPath -Type Leaf){
        $content = [System.IO.File]::ReadAllBytes($StrOrPath)
    }else{
        $content = [System.Text.Encoding]::UTF8.GetBytes($StrOrPath)
    }
    $result = [System.Convert]::ToBase64String($content)
    if($MaxLengthPerLine -le 0){
        return $result
    }else{
        $segment = ""
        for($i = 0; $i -lt $result.Length; $i += $MaxLengthPerLine){
            $segment += $result.Substring($i, [System.Math]::Min($MaxLengthPerLine, $result.Length - $i))
            $segment += "`n"
        }
        return $segment
    }
}

function Convert-HexToIP {
    param (
        [string]$hexString
    )
    $hexString = $hexString -replace '0x', '' -replace ' ', '' -replace '[^0-9A-Fa-f]', ''
    $hexString = $hexString.ToUpper()
    
    if ($hexString -notmatch '^[0-9A-F]{8}$') {
        throw "输入的字符串必须满足条件: [0-9a-fA-F]{8}"
    }
    $bytes = @()
    for ($i = 0; $i -lt 8; $i += 2) {
        $byte = $hexString.Substring($i, 2)
        $bytes += [int]::Parse($byte, [System.Globalization.NumberStyles]::HexNumber)
    }
    $ipAddress = [System.Net.IPAddress]::new($bytes)
    return $ipAddress.ToString()
}