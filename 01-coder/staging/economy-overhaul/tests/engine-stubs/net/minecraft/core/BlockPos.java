package net.minecraft.core;
public class BlockPos {
    protected int x,y,z;
    public BlockPos(int x,int y,int z){this.x=x;this.y=y;this.z=z;}
    public int x(){return x;} public int y(){return y;} public int z(){return z;}
    public BlockPos offset(int dx,int dy,int dz){return new BlockPos(x+dx,y+dy,z+dz);}
    public BlockPos relative(Direction d){return switch(d){case DOWN->offset(0,-1,0);case UP->offset(0,1,0);case NORTH->offset(0,0,-1);case SOUTH->offset(0,0,1);case WEST->offset(-1,0,0);case EAST->offset(1,0,0);};}
    public BlockPos above(){return offset(0,1,0);} public BlockPos below(){return offset(0,-1,0);}
    public BlockPos above(int n){return offset(0,n,0);} public BlockPos below(int n){return offset(0,-n,0);}
    public double distSqr(BlockPos p){return (x-p.x)*(x-p.x)+(y-p.y)*(y-p.y)+(z-p.z)*(z-p.z);}
    public BlockPos immutable(){return new BlockPos(x,y,z);}
    public int getX(){return x;} public int getY(){return y;} public int getZ(){return z;}
    public long asLong(){return ((long)x & 0x3ffffffL)<<38 | ((long)z & 0x3ffffffL)<<12 | ((long)y & 0xfffL);}
    public static BlockPos of(long value){return new BlockPos((int)(value>>38),(int)(value<<52>>52),(int)(value<<26>>38));}
    @Override public boolean equals(Object other){return other instanceof BlockPos p && x==p.x && y==p.y && z==p.z;}
    @Override public int hashCode(){return java.util.Objects.hash(x,y,z);}
    @Override public String toString(){return "BlockPos["+x+","+y+","+z+"]";}
    public static final class MutableBlockPos extends BlockPos {
        public MutableBlockPos(){super(0,0,0);}
        public MutableBlockPos set(int x,int y,int z){this.x=x;this.y=y;this.z=z;return this;}
    }
}
