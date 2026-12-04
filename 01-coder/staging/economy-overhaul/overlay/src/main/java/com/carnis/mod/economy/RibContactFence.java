package com.carnis.mod.economy;

import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.io.IOException;

/** Fence contact is disabled during unresolved work; paid pieces require their exact committed lineage. */
public final class RibContactFence {
    private RibContactFence() { }
    public static boolean allowed(ServerLevel level,BlockPos pos) {
        if (!DestructionFence.unclaimed(level,pos) || !level.getBlockState(pos).is(ModBlocks.RIB_BARRICADE.get())
                || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity piece) || piece.isRemoved() || !piece.economicIdentityValid()) return false;
        try {
            var data=HiveEconomyStore.attachIfInitialized(level);
            if (data != null && data.isWriteFailed()) return false;
            var hive=piece.economicHiveId(); var instance=piece.economicInstanceId();
            if (hive == null) return instance == null && (data == null || data.block(pos.asLong()) == null && !data.hasIndexedRibAt(pos.asLong()));
            if (instance == null || data == null || data.hasPendingPromotion(hive)) return false;
            var entry=data.uniqueRibInstance(instance);
            if (entry == null || entry.state()!=HiveSpendJournal.State.COMMITTED) return false;
            var plan=entry.plan();
            if (!hive.equals(plan.hive()) || !instance.equals(plan.targetInstance()) || plan.targetPosition()==null
                    || plan.cost()!=100 || (plan.action()!=HiveSpendJournal.Action.BUILD_RIB_X && plan.action()!=HiveSpendJournal.Action.BUILD_RIB_Z)) return false;
            var center=BlockPos.of(plan.targetPosition());
            var axis=plan.action()==HiveSpendJournal.Action.BUILD_RIB_X ? RibEconomy.Axis.X : RibEconomy.Axis.Z;
            boolean member=false;for(int i=-2;i<=2;i++)if(RibEconomy.cell(center,axis,i).equals(pos))member=true;
            if(!member || !DestructionFence.unclaimed(level,center) || !level.getBlockState(center).is(ModBlocks.RIB_BARRICADE.get())
                    || !(level.getBlockEntity(center) instanceof HiveStructureBlockEntity core) || core.isRemoved() || !core.economicIdentityValid()
                    || !hive.equals(core.economicHiveId()) || !instance.equals(core.economicInstanceId())) return false;
            var binding=data.block(center.asLong());
            return binding!=null && binding.kind()==HiveOwnership.BlockKind.RIB && hive.equals(binding.hive()) && instance.equals(binding.instance())
                    && (pos.equals(center) || data.block(pos.asLong()) == null);
        } catch(IOException | IllegalStateException failure) { return false; }
    }
}
