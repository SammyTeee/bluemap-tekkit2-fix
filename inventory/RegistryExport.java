import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.event.FMLPostInitializationEvent;
import net.minecraftforge.fml.common.registry.ForgeRegistries;
import net.minecraftforge.registries.IForgeRegistry;

@Mod(modid = "tekkitregistryexport", name = "Tekkit Registry Export", version = "1",
     acceptableRemoteVersions = "*", serverSideOnly = true, dependencies = "after:*")
public class RegistryExport {
    @Mod.EventHandler
    public void export(FMLPostInitializationEvent event) throws Exception {
        String destination = System.getProperty("tekkit.registryExport");
        if (destination == null) {
            return;
        }
        IForgeRegistry<?> registry = ForgeRegistries.BLOCKS;
        Map<String, Object> blocks = new TreeMap<>();
        for (Map.Entry<?, ?> entry : registry.getEntries()) {
            blocks.put(entry.getKey().toString(), entry.getValue());
        }
        Class<?> blockType = Class.forName("net.minecraft.block.Block");
        Class<?> stateType = Class.forName("net.minecraft.block.state.IBlockState");
        Class<?> propertyType = Class.forName("net.minecraft.block.properties.IProperty");
        MethodHandle decode = method(blockType, "func_176203_a", stateType, int.class);
        MethodHandle encode = method(blockType, "func_176201_c", int.class, stateType);
        MethodHandle getProperties = method(stateType, "func_177228_b",
                                            Class.forName("com.google.common.collect.ImmutableMap"));
        MethodHandle getName = method(propertyType, "func_177701_a", String.class);
        MethodHandle format = method(propertyType, "func_177702_a", String.class, Comparable.class);
        List<String> rows = new ArrayList<>();
        rows.add("block\tmetadata\troundtrip\tstate\tclass\terror");
        for (Map.Entry<String, Object> entry : blocks.entrySet()) {
            Object block = entry.getValue();
            for (int metadata = 0; metadata < 16; metadata++) {
                String prefix = entry.getKey() + "\t" + metadata + "\t";
                try {
                    Object state = decode.invoke(block, metadata);
                    int encoded = (int) encode.invoke(block, state);
                    Map<?, ?> properties = (Map<?, ?>) getProperties.invoke(state);
                    Map<String, String> serialized = new TreeMap<>();
                    for (Map.Entry<?, ?> property : properties.entrySet()) {
                        Object key = property.getKey();
                        String name = (String) getName.invoke(key);
                        String value = (String) format.invoke(key, property.getValue());
                        serialized.put(name, value);
                    }
                    rows.add(prefix + encoded + "\t" + serialized + "\t" + block.getClass().getName() + "\t");
                } catch (Throwable failure) {
                    if (!(failure instanceof Exception) && !(failure instanceof LinkageError)) {
                        throw (Error) failure;
                    }
                    rows.add(prefix + "\t\t" + block.getClass().getName() + "\t" + failure.getClass().getName());
                }
            }
        }
        Path output = Paths.get(destination);
        Files.write(output, rows, StandardCharsets.UTF_8);
        // The opt-in scan terminates before opening the diagnostic server's world.
        System.exit(0);
    }

    private static MethodHandle method(Class<?> owner, String name, Class<?> result, Class<?>... args)
            throws NoSuchMethodException, IllegalAccessException {
        return MethodHandles.publicLookup().findVirtual(owner, name, MethodType.methodType(result, args));
    }
}
