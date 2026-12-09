package com.carnis.mod.block.entity;
import com.carnis.mod.economy.HiveNodeIdentity; import net.minecraft.nbt.CompoundTag; import java.util.UUID;
public class FleshVeinsBlockEntity {
    private long signature, progress, last=-1;
    public long observeJam(boolean jammed,long sig,long now){if(!jammed){progress=0;last=-1;return 0;}if(last<0 || sig!=signature || now<last){if(sig!=signature || now<last)progress=0;signature=sig;last=now;return progress;}progress=Math.min(600,progress+now-last);last=now;return progress;}
    public boolean removed, pending; private net.minecraft.core.BlockPos pos; private UUID id=UUID.randomUUID(), parentId; private net.minecraft.core.BlockPos parent;
    public FleshVeinsBlockEntity(){this(new net.minecraft.core.BlockPos(0,0,0));} public FleshVeinsBlockEntity(net.minecraft.core.BlockPos p){pos=p;}
    public net.minecraft.core.BlockPos getBlockPos(){return pos;} public UUID identity(){return id;} public UUID parentIdentity(){return parentId;}
    public net.minecraft.core.BlockPos parentPos(){return parent;} public void setParent(net.minecraft.core.BlockPos p,UUID id){parent=p;parentId=id;}
 private HiveNodeIdentity identity=HiveNodeIdentity.unboundBlock();
    public boolean absorptionPending(){return pending;} public void setAbsorptionPending(boolean p){pending=p;}
    public boolean isRemoved(){return removed;} public boolean economicIdentityValid(){return identity.isValid();}
    public UUID economicHiveId(){return identity.hive();} public UUID economicInstanceId(){return identity.instance();}
    public boolean bindEconomicIdentity(UUID h,UUID i){return identity.bind(h,i);}
    public CompoundTag saveForTest(){var tag=new CompoundTag(); identity.write(tag); return tag;}
    public void loadForTest(CompoundTag tag){identity=HiveNodeIdentity.readBlock(tag);}
}
