"""Rebuild zone copper after ECOs without reusing stale filled polygons.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
import pcbnew as k
def refill(board):
 for zone in board.Zones():
  if not zone.GetIsRuleArea():zone.UnFill()
 board.BuildConnectivity()
 result=k.ZONE_FILLER(board).Fill(board.Zones())
 assert result is not False,'KiCad zone fill failed'
 return result
