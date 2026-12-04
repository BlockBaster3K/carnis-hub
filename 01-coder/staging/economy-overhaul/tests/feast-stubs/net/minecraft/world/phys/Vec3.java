package net.minecraft.world.phys; import net.minecraft.core.BlockPos;
public class Vec3 { public final double x,y,z; public Vec3(double x,double y,double z){this.x=x;this.y=y;this.z=z;} public static Vec3 atCenterOf(BlockPos p){return new Vec3(p.x+.5,p.y+.5,p.z+.5);} public double distanceToSqr(Vec3 b){return (x-b.x)*(x-b.x)+(y-b.y)*(y-b.y)+(z-b.z)*(z-b.z);} }
