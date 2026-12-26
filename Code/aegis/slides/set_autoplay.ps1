# Set every embedded video in a deck to start automatically when its slide appears and loop until the slide changes.
#     powershell -File Code\aegis\slides\set_autoplay.ps1 <deck.pptx>
param([string]$Deck)
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open((Resolve-Path $Deck).Path, 0, 0, 0)
foreach ($sl in $p.Slides) {
  foreach ($sh in $sl.Shapes) { if ($sh.Type -eq 16) { $sh.AnimationSettings.PlaySettings.PlayOnEntry = -1; $sh.AnimationSettings.PlaySettings.LoopUntilStopped = -1 } }
  $seq = $sl.TimeLine.MainSequence
  for ($i = 1; $i -le $seq.Count; $i++) { $e = $seq.Item($i); if ($e.Shape.Type -eq 16) { $e.Timing.TriggerType = 3; $e.Timing.TriggerDelayTime = 0 } }
}
$p.Save(); $p.Close(); $app.Quit()
# Cups_Y1106
