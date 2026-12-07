import com.carnis.mod.economy.NexusGroundPolicy;
import java.util.HashSet;
import java.util.Set;
public final class NexusGroundPolicyTest {
 public static void main(String[] args) {
  Set<String> solid=new HashSet<>();
  for(int x=-2;x<=2;x++)for(int z=-2;z<=2;z++)solid.add(x+":63:"+z);
  NexusGroundPolicy.Support ground=(x,y,z)->solid.contains(x+":"+y+":"+z);
  if(!NexusGroundPolicy.supported(.5,64,.5,1.3,ground))throw new AssertionError("flat site");
  solid.remove("-1:63:0");
  if(NexusGroundPolicy.supported(.5,64,.5,1.3,ground))throw new AssertionError("cliff edge");
  solid.add("-1:63:0");
  if(NexusGroundPolicy.supported(.5,65,.5,1.3,ground))throw new AssertionError("air below");
  if(NexusGroundPolicy.supported(Double.NaN,64,.5,1.3,ground))throw new AssertionError("invalid coordinates");
  System.out.println("NexusGroundPolicyTest: PASS (simulated terrain)");
 }
}
