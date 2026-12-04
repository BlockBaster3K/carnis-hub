package net.minecraft.core; public record BlockPos(int x,int y,int z) {
 public BlockPos(){this(0,0,0);} public BlockPos immutable(){return this;} public long asLong(){return ((long)x<<32)^((long)y<<16)^z;}
 public static BlockPos of(long value){return new BlockPos((int)(value>>32),(int)(value>>16)&65535,(int)value&65535);}
}
