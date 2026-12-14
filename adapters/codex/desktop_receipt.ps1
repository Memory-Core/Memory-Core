$ErrorActionPreference = 'Stop'
$data = [Console]::In.ReadToEnd() | ConvertFrom-Json
$apps = @{ codex = 'OpenAI.Codex_2p2nqsd0c76g0!App'; antigravity = 'electron.app.Antigravity' }
$app = $apps[$data.host]
if (-not $app -or $data.tag -notmatch '^[a-f0-9]{16}$') { exit 2 }
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime]
$null = [Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType=WindowsRuntime]
$xml = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType=WindowsRuntime]::new()
$xml.LoadXml('<toast><visual><binding template="ToastGeneric"><text></text></binding></visual><audio silent="true"/></toast>')
$node = $xml.SelectSingleNode('//text')
$null = $node.AppendChild($xml.CreateTextNode([string]$data.text))
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
$toast.Group = 'local-memory'
$toast.Tag = $data.tag
$manager = [Windows.UI.Notifications.ToastNotificationManager]
$notifier = $manager::CreateToastNotifier($app)
if ($notifier.Setting -ne 'Enabled') { exit 3 }
# A repeated receipt retains one entry in Notification Center.
$previous = @($manager::History.GetHistory($app) | Where-Object {
    $_.Group -eq $toast.Group -and $_.Tag -eq $toast.Tag -and
    $_.Content.SelectSingleNode('//text').InnerText -eq $data.text
})
if ($previous.Count -eq 0) { $notifier.Show($toast) }
foreach ($attempt in 1..8) {
    $entry = @($manager::History.GetHistory($app) | Where-Object {
        $_.Group -eq $toast.Group -and $_.Tag -eq $toast.Tag -and
        $_.Content.SelectSingleNode('//text').InnerText -eq $data.text
    })
    if ($entry.Count -gt 0) { Write-Output 'confirmed'; exit 0 }
    Start-Sleep -Milliseconds 120
}
exit 4
