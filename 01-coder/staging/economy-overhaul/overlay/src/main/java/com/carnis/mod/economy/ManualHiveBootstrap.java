package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** Explicit new manual objects only. Never infer ownership from an unloaded area. */
public final class ManualHiveBootstrap {
    public static final int RADIUS = 32;
    public static final String PENDING = "carnis:manual_tendril_pending";
    private ManualHiveBootstrap() { }
    private static UUID id(String kind, UUID source) {
        return UUID.nameUUIDFromBytes(("carnis:manual:" + kind + ":" + source).getBytes(StandardCharsets.UTF_8));
    }
    public record Selection(String status, UUID hive) { }
    private static boolean near(BlockPos a, BlockPos b) {
        double x=(double)a.getX()-b.getX(), y=(double)a.getY()-b.getY(), z=(double)a.getZ()-b.getZ();
        return x*x+y*y+z*z <= RADIUS * RADIUS;
    }
    /** Requires every intersecting chunk loaded; stale or unconfirmed hearts block the decision. */
    public static Selection select(ServerLevel level, HiveEconomyData data, BlockPos center, BlockPos exclude) {
        int minX=(center.getX()-RADIUS)>>4, maxX=(center.getX()+RADIUS)>>4;
        int minZ=(center.getZ()-RADIUS)>>4, maxZ=(center.getZ()+RADIUS)>>4;
        UUID selected=null; int count=0;
        for(int x=minX;x<=maxX;x++) for(int z=minZ;z<=maxZ;z++) {
            var chunk=level.getChunkSource().getChunkNow(x,z);
            if(chunk==null) return new Selection("unloaded",null);
            for(var be:chunk.getBlockEntities().values()) if(be instanceof PulsingHeartBlockEntity heart) {
                BlockPos p=heart.getBlockPos();
                if(p.equals(exclude) || !near(p,center)) continue;
                var check=HiveGameDiagnostics.heart(level,p,data);
                if(check.status()!=HiveGameDiagnostics.Status.MATCH || data.starterForHive(check.hive())==null)
                    return new Selection("unconfirmed_heart",null);
                selected=check.hive(); count++;
            }
        }
        // An indexed but missing or mismatched heart is not proof that it vanished.
        for(var b:data.knownBlocks()) if(b.kind()==HiveOwnership.BlockKind.HEART) {
            BlockPos p=BlockPos.of(b.position());
            if(!p.equals(exclude) && near(p,center)
                    && HiveGameDiagnostics.heart(level,p,data).status()!=HiveGameDiagnostics.Status.MATCH)
                return new Selection("indexed_heart_unconfirmed",null);
        }
        if(count>1) return new Selection("multiple_hearts",null);
        return new Selection(count==1 ? "one" : "none",selected);
    }
    private static BlockPos anchor(ServerLevel level, HiveEconomyData data, BlockPos center, BlockPos excluded) {
        BlockPos above=center.offset(0,1,0);
        if(!above.equals(excluded) && level.isInWorldBounds(above) && level.hasChunkAt(above) && data.block(above.asLong())==null && !data.claimsSpendPosition(above.asLong())
                && !data.claimsPromotionPosition(above.asLong())) return above;
        for(int dy=0;dy<=2;dy++) for(int x=-1;x<=1;x++) for(int z=-1;z<=1;z++) {
            BlockPos p=center.offset(x,dy,z);
            if(p.equals(excluded) || !level.isInWorldBounds(p) || !level.hasChunkAt(p) || data.block(p.asLong())!=null || data.claimsSpendPosition(p.asLong())
                    || data.claimsPromotionPosition(p.asLong())) continue;
            return p;
        }
        return null;
    }
    private static UUID existingOrNew(ServerLevel level, HiveEconomyData data, UUID source, BlockPos center, BlockPos exclude) {
        var prior=data.starter(source);
        if(prior!=null) return prior.plan().hive();
        Selection s=select(level,data,center,exclude);
        if("one".equals(s.status())) return s.hive();
        if(!"none".equals(s.status())) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_wait source={} pos={} reason={}",source,center,s.status());
            return null;
        }
        BlockPos pos=anchor(level,data,center,exclude);
        if(pos==null) return null;
        UUID hive=id("hive",source);
        var result=data.startFocusDurably(new HiveStarterJournal.Plan(source,hive,pos.asLong(),id("anchor",source)));
        if(result!=HiveStarterJournal.Result.APPLIED && result!=HiveStarterJournal.Result.ALREADY_APPLIED) return null;
        CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_focus source={} hive={} pos={} grant=150 world_save_atomic=false",source,hive,pos);
        return hive;
    }
    /** Called after the entity has actually joined the level, not in the join event. */
    public static boolean tendril(ServerLevel level, LivingEntity entity) {
        if(!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if(!entity.getPersistentData().getBoolean(PENDING) || entity.level()!=level || !entity.isAlive()
                || entity.isRemoved() || level.getEntity(entity.getUUID())!=entity || !level.hasChunkAt(entity.blockPosition())) return false;
        try {
            var data=HiveEconomyStore.openOrInitializeNewWorld(level);
            if(data.isWriteFailed() || data.hasConsumedBulbBuilder(entity.getUUID())) return false;
            var identity=HiveNodeIdentity.readEntity(entity.getPersistentData(),entity.getUUID());
            if(!identity.isValid() || entity.getPersistentData().contains(HiveFocusGame.NATURAL_SOURCE)) return false;
            var prior=data.entity(entity.getUUID()); UUID hive;
            if(prior!=null) {
                if(prior.kind()!=HiveOwnership.EntityKind.MEMBER || !identity.isBound() || !prior.hive().equals(identity.hive())) return false;
                hive=prior.hive();
            } else {
                if(identity.isBound()) return false;
                hive=existingOrNew(level,data,entity.getUUID(),entity.blockPosition(),null);
                if(hive==null || !data.bindEntity(entity.getUUID(),hive,HiveOwnership.EntityKind.MEMBER)) return false;
            }
            if(!identity.bind(hive,entity.getUUID())) return false;
            identity.write(entity.getPersistentData()); data.flushDurably();
            if(!hive.equals(HiveFocusGame.memberHive(level,entity))) return false;
            entity.getPersistentData().remove(PENDING);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_tendril_bound entity={} hive={} world_save_atomic=false",entity.getUUID(),hive);
            return true;
        } catch(IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_tendril_error entity={} reason={} world_save_atomic=false",entity.getUUID(),failure.toString());
            return false;
        }
    }
    /** The pending source was created for this exact player-placed block entity. */
    public static boolean heart(ServerLevel level, PulsingHeartBlockEntity heart, UUID source) {
        if(!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        BlockPos pos=heart.getBlockPos();
        if(source==null || heart.isRemoved() || !heart.economicIdentityValid() || !level.hasChunkAt(pos)
                || level.getBlockEntity(pos)!=heart || !level.getBlockState(pos).is(com.carnis.mod.init.ModBlocks.PULSING_HEART.get())) return false;
        try {
            var data=HiveEconomyStore.openOrInitializeNewWorld(level);
            UUID instance=id("heart",source), hive; var prior=data.block(pos.asLong());
            if(prior!=null) {
                if(prior.kind()!=HiveOwnership.BlockKind.HEART || !instance.equals(prior.instance())) return false;
                hive=prior.hive();
            } else {
                if(heart.economicHiveId()!=null || data.claimsSpendPosition(pos.asLong())
                        || data.claimsPromotionPosition(pos.asLong())) return false;
                hive=existingOrNew(level,data,source,pos,pos);
                if(hive==null || !data.bindBlock(pos.asLong(),instance,hive,HiveOwnership.BlockKind.HEART)) return false;
            }
            if(heart.economicHiveId()==null && !heart.bindEconomicIdentity(hive,instance)) return false;
            if(!hive.equals(heart.economicHiveId()) || !instance.equals(heart.economicInstanceId())) return false;
            var mature=data.matureFocus(hive,pos.asLong(),instance);
            if(mature!=HiveStarterJournal.Result.APPLIED && mature!=HiveStarterJournal.Result.ALREADY_APPLIED) return false;
            data.flushDurably();
            if(HiveGameDiagnostics.heart(level,pos,data).status()!=HiveGameDiagnostics.Status.MATCH) return false;
            CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_heart_bound pos={} hive={} instance={} balance={} reserve={} world_save_atomic=false",pos,hive,instance,data.available(hive),data.reserve(hive));
            return true;
        } catch(IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_heart_error pos={} reason={} world_save_atomic=false",pos,failure.toString());
            return false;
        }
    }
    /** At most one attempt per confirmed heart; an uncertain crash is not retried. */
    public static boolean claimStar(ServerLevel level, PulsingHeartBlockEntity heart) {
        try {
            var data=HiveEconomyStore.attachExisting(level);
            UUID hive=heart.economicHiveId(), instance=heart.economicInstanceId();
            if(hive==null || instance==null || HiveGameDiagnostics.heart(level,heart.getBlockPos(),data).status()!=HiveGameDiagnostics.Status.MATCH) return false;
            return data.claimManualStarDurably(hive,heart.getBlockPos().asLong(),instance);
        } catch(IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=manual_star_error pos={} reason={} world_save_atomic=false",heart.getBlockPos(),failure.toString());
            return false;
        }
    }
}
