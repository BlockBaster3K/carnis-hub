#!/usr/bin/env python3
"""Exercise the exact integrated server method against minimal in-memory stubs.

This is not a Forge, dedicated-server, packet-delivery or client sound test.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


def method(source):
    start = source.index('    private static void sendHuntPulse(')
    left = source.index('{', start); depth = 1; end = left + 1
    while depth:
        if end >= len(source): raise ValueError('unterminated sendHuntPulse')
        if source[end] == '{': depth += 1
        if source[end] == '}': depth -= 1
        end += 1
    return source[start:end]


JAVA = r'''
import java.util.*;
public final class HuntPulseBehavior {
    private static final String HUNT_DIM="carnis:hunt_dim", HUNT_UNTIL="carnis:hunt_until",
        HUNT_NEAREST="carnis:hunt_nearest", HUNT_SENT_AT="carnis:hunt_sent_at";
    private static final double HUNT_RADIUS=32.0D;
    private static final long HUNT_HOLD_TICKS=40L, HUNT_REFRESH_TICKS=10L;
    static class CompoundTag {
        Map<String,Object> map = new HashMap<>();
        String getString(String k) { return (String)map.getOrDefault(k, ""); }
        long getLong(String k) { return (Long)map.getOrDefault(k, 0L); }
        float getFloat(String k) { return (Float)map.getOrDefault(k, 0F); }
        void putString(String k,String v) { map.put(k,v); }
        void putLong(String k,long v) { map.put(k,v); }
        void putFloat(String k,float v) { map.put(k,v); }
    }
    static class ServerPlayer { final CompoundTag data=new CompoundTag(); CompoundTag getPersistentData() { return data; } }
    static class Mob { double distance; Mob(double d){distance=d;} double distanceTo(ServerPlayer p){return distance;} }
    static class ServerLevel { long time; String name="world"; long getGameTime(){return time;} }
    static String dimension(ServerLevel l){return l.name;}
    static class ModMessages { static List<Float> sent=new ArrayList<>();
        static void sendHuntPulse(ServerPlayer p,float nearest){sent.add(nearest);} }
    static void check(boolean ok,String message){if(!ok)throw new AssertionError(message);}
%s
    public static void main(String[] args){
        ServerPlayer player=new ServerPlayer(); ServerLevel level=new ServerLevel(); Mob hunter=new Mob(25);
        level.time=1; sendHuntPulse(player,hunter,level); check(ModMessages.sent.equals(List.of(25F)),"initial distance");
        hunter.distance=4; level.time=2; sendHuntPulse(player,hunter,level);
        hunter.distance=29; level.time=10; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.size()==1,"rate-limited");
        level.time=11; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.equals(List.of(25F,4F)),"previous window minimum");
        level.time=12; sendHuntPulse(player,hunter,level); level.time=21; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.equals(List.of(25F,4F,29F)),"distance can grow during continuous chase");
        Mob second=new Mob(3); sendHuntPulse(player,second,level); level.time=30; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.size()==3,"multiple hunters share rate limit");
        level.time=31; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.get(3)==3F,"nearest of multiple hunters");
        int size=ModMessages.sent.size(); hunter.distance=33; level.time=80; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.size()==size,"out of range ignored");
        hunter.distance=20; level.time=81; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.size()==size+1 && ModMessages.sent.get(size)==20F,"new chase resets window");
        level.name="other"; level.time=82; hunter.distance=17; sendHuntPulse(player,hunter,level);
        check(ModMessages.sent.get(size+1)==17F,"dimension switch resets window");
        System.out.println("HuntPulseBehavior: PASS (real method, stubbed server; not Forge gameplay)");
    }
}
'''

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--candidate',required=True,type=Path); args=ap.parse_args()
    source=(args.candidate/'src/main/java/com/carnis/mod/entity/ai/HiveSwarmCoordinator.java').read_text(encoding='utf-8')
    names=('HUNT_RADIUS','HUNT_HOLD_TICKS','HUNT_REFRESH_TICKS')
    expected=('32.0D','40L','10L')
    for name,value in zip(names,expected):
        if not re.search(r'\b'+name+r'\s*=\s*'+re.escape(value)+r'\s*;',source):
            raise SystemExit(f'production constant mismatch: {name}')
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory); java=path/'HuntPulseBehavior.java'; java.write_text(JAVA % method(source),encoding='utf-8')
        if os.environ.get('ECJ_JAR'):
            compiler=[os.environ.get('JAVA','java'),'-jar',os.environ['ECJ_JAR'],'-17','-d',directory,str(java)]
        else: compiler=[os.environ.get('JAVAC','javac'),'--release','17','-d',directory,str(java)]
        subprocess.run(compiler,check=True)
        subprocess.run([os.environ.get('JAVA','java'),'-cp',directory,'HuntPulseBehavior'],check=True)
if __name__=='__main__': main()
