package tekkitmap;
import com.google.gson.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.logging.Logger;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.event.*;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.FMLCommonHandler;
@Mod(modid="tekkitmapplayers",name="Tekkit Map Players",version="0.1.0",acceptableRemoteVersions="*")
public class MapPlayers {
    private final Properties config = new Properties();
    private Path feed;
    private int ticks;
    private boolean warned;
    @Mod.EventHandler public void start(FMLServerStartedEvent event) throws Exception {
        Path file = Paths.get("config/tekkitmap.properties");
        if (!Files.exists(file)) return;
        try(java.io.Reader reader=Files.newBufferedReader(file)){ config.load(reader); }
        feed=Paths.get(config.getProperty("webroot")).resolve("live/players");
        if (!Files.isRegularFile(feed.getParent().getParent().resolve("data/settings.json"))) {
            Logger.getLogger("TekkitMap").warning("Set webroot to the BlueMap web directory");
            feed=null;
            return;
        }
        Files.createDirectories(feed.getParent());
        Path backup=feed.resolveSibling("players.before-tekkitmap");
        if(Files.isRegularFile(feed) && !Files.exists(backup)) Files.copy(feed,backup);
        write(new JsonArray());
        MinecraftForge.EVENT_BUS.register(this);
    }
    private void write(JsonArray players) throws Exception {
        JsonObject out=new JsonObject();
        out.add("players",players);
        Path tmp=Files.createTempFile(feed.getParent(),"players",".tmp");
        try {
            Files.write(tmp,out.toString().getBytes(StandardCharsets.UTF_8));
            Files.move(tmp,feed,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
        } finally { Files.deleteIfExists(tmp); }
    }
    private Object call(Object target,String name) throws Exception {
        return target.getClass().getMethod(name).invoke(target);
    }
    @SubscribeEvent public void tick(TickEvent.ServerTickEvent event) {
        if(event.phase!=TickEvent.Phase.END || ++ticks%20!=0) return;
        try {
            Object server=FMLCommonHandler.instance().getMinecraftServerInstance();
            List<?> online=(List<?>)call(call(server,"func_184103_al"),"func_181057_v");
            JsonArray players=new JsonArray();
            for(Object p:online){
                String world=config.getProperty("dimension."+p.getClass().getField("field_71093_bK").getInt(p));
                if(world==null || (Boolean)call(p,"func_82150_aj") || (Boolean)call(p,"func_175149_v")) continue;
                JsonObject entry=new JsonObject(), pos=new JsonObject();
                entry.addProperty("world",world);
                entry.addProperty("uuid",call(p,"func_110124_au").toString());
                entry.addProperty("name",call(p,"func_70005_c_").toString());
                String[] fields={"field_70165_t","field_70163_u","field_70161_v"};
                for(int i=0;i<3;i++) pos.addProperty("xyz".substring(i,i+1),p.getClass().getField(fields[i]).getDouble(p));
                entry.add("position",pos);
                players.add(entry);
            }
            write(players);
            warned=false;
        } catch(Exception ex){ if(!warned) Logger.getLogger("TekkitMap").warning(ex.toString()); warned=true; }
    }
    @Mod.EventHandler public void stop(FMLServerStoppingEvent event) throws Exception {
        if(feed!=null){ MinecraftForge.EVENT_BUS.unregister(this); write(new JsonArray()); }
    }
}

