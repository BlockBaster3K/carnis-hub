from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
burn=(p/'block/FleshIncineration.java').read_text()
purifier=(p/'item/BioPurifierItem.java').read_text()
assert burn.index('!level.getBlockState(pos).equals(state)') < burn.index('DestructionFence.allowed(level, pos)') < burn.index('level.setBlockAndUpdate(pos, ModBlocks.CHARRED_FLESH')
veins=purifier[purifier.index('} else if (state.is(ModBlocks.FLESH_VEINS.get()))'):]
assert veins.index('DestructionFence.allowed(level, pos)') < veins.index('level.setBlockAndUpdate(pos, replacement)')
assert 'FleshIncineration.tryBurn(level, pos, state)' in purifier
print('check_destruction_overlay: PASS (source structure only)')
