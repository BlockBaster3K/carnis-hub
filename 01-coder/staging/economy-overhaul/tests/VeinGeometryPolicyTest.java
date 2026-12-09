import com.carnis.mod.world.infection.VeinGeometryPolicy;
import com.carnis.mod.world.infection.VeinGeometryPolicy.Pos;
import java.util.*;
public class VeinGeometryPolicyTest {
 static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
 static Pos p(int x,int y,int z) { return new Pos(x,y,z); }
 static Map<Pos,Integer> tiers(List<Pos> v,List<Pos> flesh) {return VeinGeometryPolicy.calculate(v,flesh,Set.of(),Map.of());}
 public static void main(String[] args) {
  var a=p(0,1,0);var b=p(1,1,0);var c=p(2,1,0);var d=p(3,1,0);
  var floor=List.of(p(0,0,0),p(1,0,0),p(2,0,0),p(3,0,0));
  var same=tiers(List.of(a,b,c,d),floor);
  check(same.values().stream().allMatch(t->t==1),"chain parallel to nearest flesh remains T1");
  var away=p(1,2,0); var ext=tiers(List.of(a,b,c,d,away),floor);
  check(ext.get(b)==2 && ext.get(away)==1,"one outward vein raises adjacent near-flesh predecessor");
  var temp=VeinGeometryPolicy.calculate(List.of(a),floor,List.of(),Set.of(),Map.of());
  check(temp.get(a)==1,"soil anchors do not add enclosing flesh tiers");
  var ring=List.of(p(-1,1,0),p(1,1,0),p(0,1,-1),p(0,1,1));
  check(tiers(List.of(a),ring).get(a)==4,"four flesh neighbours yield T4");
  var jam=VeinGeometryPolicy.calculate(List.of(a,b),ring.subList(0,3),Set.of(a,b),Map.of(a,599L,b,600L));
  check(jam.get(a)==3 && jam.get(b)==4,"jam maturation only after uninterrupted delay");
  check(VeinGeometryPolicy.calculate(List.of(a),List.of(),Set.of(a),Map.of(a,600L)).isEmpty(),"no anchor does not invent a tier");
  var more=tiers(List.of(a,b,c,d),List.of(p(0,0,0)));
  check(more.get(a)==4, "strictly outward line reaches T4");
  check(tiers(List.of(a,b,c,d),floor).get(a)==1,"new nearby flesh recalculates tier down");
  System.out.println("VeinGeometryPolicyTest: PASS (pure geometry, not world integration)");
 }
}
