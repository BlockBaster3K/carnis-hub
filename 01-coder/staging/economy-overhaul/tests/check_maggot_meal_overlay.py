from pathlib import Path
root=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
s=(root/'entity/BiomassMaggotEntity.java').read_text()
reg=s.split('registerGoals()',1)[1].split('@Override protected void customServerAiStep',1)[0]
assert 'new EatMeatGoal()' in reg
body=s.split('private final class EatMeatGoal extends Goal',1)[1].split('private final class BurrowGoal',1)[0]
tick=body.split('@Override public void tick()',1)[1]
assert tick.index('MaggotItemMeal.capture(') < tick.index('!mayWork()') < tick.index('MaggotItemMeal.consume(meal)')
assert 'getPersistentData().putInt(FED_COUNT' not in tick and '.shrink(' not in tick
assert 'playSound(SoundEvents.GENERIC_EAT' in tick
print('check_maggot_meal_overlay: PASS (source structure only)')
