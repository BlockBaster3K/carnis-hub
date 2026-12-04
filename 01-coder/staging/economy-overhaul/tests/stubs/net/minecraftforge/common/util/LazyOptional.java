package net.minecraftforge.common.util;
public final class LazyOptional<T> {
    private final T value;
    public LazyOptional(T value){this.value=value;}
    public boolean isPresent(){return value!=null;}
    public void ifPresent(java.util.function.Consumer<T> fn){if(value!=null)fn.accept(value);}
}
