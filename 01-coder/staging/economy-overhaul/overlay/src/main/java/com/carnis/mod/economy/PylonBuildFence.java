package com.carnis.mod.economy;

import com.carnis.mod.block.SynapticPylonBlock;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.block.entity.NeuralMossBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.util.UUID;

/** Transient per-segment proof; the journal remains separate from chunk persistence. */
public final class PylonBuildFence {
    private static final SynapticPylonBlock.Part[] PARTS={SynapticPylonBlock.Part.BASE,SynapticPylonBlock.Part.LOWER,
            SynapticPylonBlock.Part.UPPER,SynapticPylonBlock.Part.CROWN};
    private PylonBuildFence() { }
    public enum Identity { UNBOUND, PARTIAL, BOUND }
    public static final class Session {
        private final ServerLevel level; private final HiveEconomyData data; private final BlockPos root;
        private final UUID hive, instance; private final BlockState[] before=new BlockState[4], placed=new BlockState[4];
        private final HiveStructureBlockEntity[] entities=new HiveStructureBlockEntity[4];
        private NeuralMossBlockEntity moss; private int progress;
        private Session(ServerLevel level,HiveEconomyData data,BlockPos root,UUID hive,UUID instance) {
            this.level=level;this.data=data;this.root=root.immutable();this.hive=hive;this.instance=instance;
        }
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
        if(e==null || e.state()!=HiveSpendJournal.State.HELD || e.plan().action()!=HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON
                || !s.hive.equals(e.plan().hive()) || !s.instance.equals(e.plan().targetInstance())
                || e.plan().targetPosition()==null || e.plan().targetPosition().longValue()!=s.root.asLong()) return false;
        for(int i=-1;i<4;i++){
            boolean found=false;for(long p:HiveSpendJournal.positions(e.plan()))if(p==s.root.offset(0,i,0).asLong())found=true;
            if(!found)return false;
        }
        return true;
    }
    public static Session capture(ServerLevel level,HiveEconomyData data,BlockPos root,UUID hive,UUID instance) {
        if(level==null || data==null || root==null || hive==null || instance==null)return null;
        var s=new Session(level,data,root,hive,instance);
        for(int i=0;i<4;i++) {
            var p=root.above(i);
            if(!noOtherClaims(s,p,null) || data.block(p.asLong())!=null)return null;
            var state=level.getBlockState(p);var be=level.getBlockEntity(p);
            if(i==0){
                if(!state.is(ModBlocks.NEURAL_MOSS.get()) || !(be instanceof NeuralMossBlockEntity moss) || moss.isRemoved())return null;
                s.moss=moss;
            }else if ((!state.isAir() && !state.canBeReplaced()) || state.hasBlockEntity() || be!=null)return null;
            s.before[i]=state;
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
        for(int i=0;i<4;i++) {
            if(i==skip)continue;
            var p=s.root.above(i);
            if(!noOtherClaims(s,p,tx))return false;
            var index=s.data.block(p.asLong());
            if(index!=null && !(i==0 && mode!=Identity.UNBOUND && index.kind()==HiveOwnership.BlockKind.SYNAPTIC_PYLON
                    && s.hive.equals(index.hive()) && s.instance.equals(index.instance())))return false;
            var state=s.level.getBlockState(p);var be=s.level.getBlockEntity(p);
            if(i<s.progress){
                if(!s.placed[i].equals(state) || be!=s.entities[i] || !identity(s,s.entities[i],mode))return false;
            }else if(!s.before[i].equals(state) || (i==0 ? be!=s.moss || s.moss.isRemoved() : be!=null))return false;
        }
        return true;
    }
    public static boolean initial(Session s,UUID tx){return s!=null && s.progress==0 && intact(s,tx,Identity.UNBOUND,-1);}
    public static boolean canPlace(Session s,UUID tx,int part){return s!=null && part>=0 && part<4 && s.progress==part && intact(s,tx,Identity.UNBOUND,-1);}
    public static boolean accept(Session s,UUID tx,int part) {
        if(s==null || part<0 || part>=4 || s.progress!=part || !intact(s,tx,Identity.UNBOUND,part))return false;
        var pos=s.root.above(part);
        if(!noOtherClaims(s,pos,tx) || s.data.block(pos.asLong())!=null)return false;
        var state=s.level.getBlockState(pos);
        if(!state.is(ModBlocks.SYNAPTIC_PYLON.get()) || state.getValue(SynapticPylonBlock.PART)!=PARTS[part]
                || !(s.level.getBlockEntity(pos) instanceof HiveStructureBlockEntity be) || !identity(s,be,Identity.UNBOUND))return false;
        s.placed[part]=state;s.entities[part]=be;s.progress++;return true;
    }
    public static boolean complete(Session s,UUID tx,Identity mode){return s!=null && s.progress==4 && intact(s,tx,mode,-1);}
    public static HiveStructureBlockEntity entity(Session s,int part){return s==null || part<0 || part>=4 ? null : s.entities[part];}
}
