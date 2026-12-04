package com.carnis.mod.economy;

import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.util.UUID;

/** Transient construction evidence; fence connection properties may legitimately update. */
public final class RibBuildFence {
    private RibBuildFence() { }
    public enum Identity { UNBOUND, PARTIAL, BOUND }
    public static final class Session {
        private final ServerLevel level; private final HiveEconomyData data; private final BlockPos center;
        private final RibEconomy.Axis axis; private final UUID hive, instance;
        private final BlockState[] before=new BlockState[5], supports=new BlockState[5];
        private final Object[] supportEntities=new Object[5]; private final HiveStructureBlockEntity[] parts=new HiveStructureBlockEntity[5];
        private int progress;
        private Session(ServerLevel level,HiveEconomyData data,BlockPos center,RibEconomy.Axis axis,UUID hive,UUID instance) {
            this.level=level;this.data=data;this.center=center.immutable();this.axis=axis;this.hive=hive;this.instance=instance;
        }
        private BlockPos cell(int i){return RibEconomy.cell(center,axis,i-2);}
        private BlockPos support(int i){return cell(i).below();}
    }
    private static boolean loaded(ServerLevel l,BlockPos p){return l != null && p != null && l.isInWorldBounds(p) && l.hasChunkAt(p) && l.getWorldBorder().isWithinBounds(p);}
    private static boolean noOtherClaims(Session s,BlockPos p,UUID tx) {
        if (!loaded(s.level,p) || s.data.isWriteFailed() || s.data.hasPendingPromotion(s.hive)
                || s.data.claimsPromotionPosition(p.asLong())
                || (tx==null ? s.data.claimsSpendPosition(p.asLong()) : s.data.claimsSpendPositionExcept(p.asLong(),tx))) return false;
        for(Direction d:Direction.values()) {
            var adjacent=p.relative(d);
            if(s.level.isInWorldBounds(adjacent) && (s.data.claimsPromotionPosition(adjacent.asLong())
                    || (tx==null ? s.data.claimsSpendPosition(adjacent.asLong()) : s.data.claimsSpendPositionExcept(adjacent.asLong(),tx)))) return false;
        }
        return true;
    }
    private static boolean owns(Session s,UUID tx) {
        if(tx==null)return true;
        var e=s.data.spend(tx);
        var action=s.axis==RibEconomy.Axis.X ? HiveSpendJournal.Action.BUILD_RIB_X : HiveSpendJournal.Action.BUILD_RIB_Z;
        if(e==null || e.state()!=HiveSpendJournal.State.HELD || e.plan().action()!=action || !s.hive.equals(e.plan().hive())
                || !s.instance.equals(e.plan().targetInstance()) || e.plan().targetPosition()==null
                || e.plan().targetPosition().longValue()!=s.center.asLong())return false;
        for(int i=0;i<5;i++)for(var p:new BlockPos[]{s.cell(i),s.support(i)}){
            boolean found=false;for(long c:HiveSpendJournal.positions(e.plan()))if(c==p.asLong())found=true;
            if(!found)return false;
        }
        return true;
    }
    public static Session capture(ServerLevel level,HiveEconomyData data,BlockPos center,RibEconomy.Axis axis,UUID hive,UUID instance) {
        if(level==null || data==null || center==null || axis==null || hive==null || instance==null)return null;
        var s=new Session(level,data,center,axis,hive,instance);
        for(int i=0;i<5;i++){
            var support=s.support(i);var cell=s.cell(i);
            if(!noOtherClaims(s,cell,null) || !noOtherClaims(s,support,null) || data.block(cell.asLong())!=null || data.block(support.asLong())!=null)return null;
            var supportState=level.getBlockState(support);var supportEntity=level.getBlockEntity(support);
            if(!supportState.isSolidRender(level,support))return null;
            // Unrecognised block entities have no owner proof; do not silently treat them as ordinary terrain.
            boolean recognised=ReinfectBufferEconomy.kind(supportState)!=null || TissueBufferEconomy.kind(supportState)!=null;
            if ((supportEntity!=null || supportState.hasBlockEntity()) && !recognised) return null;
            if (supportState.hasBlockEntity() && supportEntity==null) return null;
            var state=level.getBlockState(cell);
            if(i==2 ? !state.is(ModBlocks.SINEW_SPIKES.get()) : !state.isAir() && !state.canBeReplaced())return null;
            if(state.hasBlockEntity() || level.getBlockEntity(cell)!=null)return null;
            s.before[i]=state;s.supports[i]=supportState;s.supportEntities[i]=supportEntity;
        }
        return s;
    }
    private static boolean identity(Session s,HiveStructureBlockEntity be,Identity mode) {
        if(be==null || be.isRemoved() || !be.economicIdentityValid())return false;
        boolean empty=be.economicHiveId()==null && be.economicInstanceId()==null;
        boolean bound=s.hive.equals(be.economicHiveId()) && s.instance.equals(be.economicInstanceId());
        return mode==Identity.UNBOUND ? empty : mode==Identity.BOUND ? bound : empty || bound;
    }
    private static boolean intact(Session s,UUID tx,Identity mode,int skip) {
        if(s==null || !owns(s,tx))return false;
        for(int i=0;i<5;i++) {
            var support=s.support(i);var cell=s.cell(i);
            if(!noOtherClaims(s,support,tx) || s.data.block(support.asLong())!=null
                    || !s.supports[i].equals(s.level.getBlockState(support)) || s.supportEntities[i]!=s.level.getBlockEntity(support)
                    || !s.level.getBlockState(support).isSolidRender(s.level,support))return false;
            if(i==skip)continue;
            if(!noOtherClaims(s,cell,tx))return false;
            var index=s.data.block(cell.asLong());
            if(index!=null && !(i==2 && mode!=Identity.UNBOUND && index.kind()==HiveOwnership.BlockKind.RIB
                    && s.hive.equals(index.hive()) && s.instance.equals(index.instance())))return false;
            var state=s.level.getBlockState(cell);var be=s.level.getBlockEntity(cell);
            if(i<s.progress){
                // Fence connections change as later neighbours are placed; the BE object must stay the same.
                if(!state.is(ModBlocks.RIB_BARRICADE.get()) || be!=s.parts[i] || !identity(s,s.parts[i],mode))return false;
            }else if(!s.before[i].equals(state) || state.hasBlockEntity() || be!=null)return false;
        }
        return true;
    }
    public static boolean initial(Session s,UUID tx){return s!=null && s.progress==0 && intact(s,tx,Identity.UNBOUND,-1);}
    public static boolean canPlace(Session s,UUID tx,int offset){return s!=null && offset>=-2 && offset<=2 && s.progress==offset+2 && intact(s,tx,Identity.UNBOUND,-1);}
    public static boolean accept(Session s,UUID tx,int offset) {
        if(s==null || offset< -2 || offset>2 || s.progress!=offset+2 || !intact(s,tx,Identity.UNBOUND,offset+2))return false;
        int i=offset+2;var p=s.cell(i);
        if(!noOtherClaims(s,p,tx) || s.data.block(p.asLong())!=null || !s.level.getBlockState(p).is(ModBlocks.RIB_BARRICADE.get())
                || !(s.level.getBlockEntity(p) instanceof HiveStructureBlockEntity be) || !identity(s,be,Identity.UNBOUND))return false;
        s.parts[i]=be;s.progress++;return true;
    }
    public static boolean complete(Session s,UUID tx,Identity mode){return s!=null && s.progress==5 && intact(s,tx,mode,-1);}
    public static HiveStructureBlockEntity entity(Session s,int offset){return s==null || offset< -2 || offset>2 ? null : s.parts[offset+2];}
}
