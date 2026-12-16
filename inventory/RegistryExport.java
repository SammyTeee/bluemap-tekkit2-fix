import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.FMLCommonHandler;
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
        Map<Object, String> ids = new IdentityHashMap<>();
        for (Map.Entry<?, ?> entry : registry.getEntries()) {
            blocks.put(entry.getKey().toString(), entry.getValue());
            ids.put(entry.getValue(), entry.getKey().toString());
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
        MethodHandle getBlock = method(stateType, "func_177230_c", blockType);
        MethodHandle debark = MethodHandles.publicLookup().findStatic(Class.forName("pl.asie.debark.DebarkMod"),
            "debarkedLogFor", MethodType.methodType(stateType, stateType));
        Class<?> fluidType = Class.forName("net.minecraftforge.fluids.Fluid");
        Class<?> fluidBlockType = Class.forName("net.minecraftforge.fluids.IFluidBlock");
        MethodHandle getFluid = method(fluidBlockType, "getFluid", fluidType);
        MethodHandle getStill = method(fluidType, "getStill", Class.forName("net.minecraft.util.ResourceLocation"));
        MethodHandle getColor = method(fluidType, "getColor", int.class);
        Class<?> carvableType = Class.forName("team.chisel.api.block.ICarvable");
        Class<?> variationType = Class.forName("team.chisel.api.block.VariationData");
        MethodHandle getVariationIndex = method(carvableType, "getVariationIndex", int.class, stateType);
        MethodHandle getVariation = method(carvableType, "getVariationData", variationType, int.class);
        MethodHandle getPath = MethodHandles.publicLookup().findGetter(variationType, "path", String.class);
        List<String> rows = new ArrayList<>();
        List<String> links = new ArrayList<>();
        List<String> fluids = new ArrayList<>();
        List<String> chisels = new ArrayList<>();
        rows.add("block\tmetadata\troundtrip\tstate\tclass\terror");
        links.add("source\tmetadata\tdebarked\tdebarked_metadata");
        fluids.add("block\tstill\targb");
        chisels.add("block\tmetadata\tvariation");
        for (Map.Entry<String, Object> entry : blocks.entrySet()) {
            Object block = entry.getValue();
            if (fluidBlockType.isInstance(block)) {
                try {
                    Object fluid = getFluid.invoke(block);
                    int color = (int) getColor.invoke(fluid);
                    fluids.add(entry.getKey() + "\t" + getStill.invoke(fluid) + "\t" + Integer.toHexString(color));
                } catch (Throwable failure) {
                    if (!(failure instanceof Exception) && !(failure instanceof LinkageError)) {
                        throw (Error) failure;
                    }
                    System.err.println("Could not read fluid for " + entry.getKey() + ": " + failure);
                }
            }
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
                    if (metadata == encoded && serialized.containsKey("axis")) {
                        Object strippedState = debark.invoke(state);
                        if (strippedState != null) {
                            Object strippedBlock = getBlock.invoke(strippedState);
                            int strippedMetadata = (int) encode.invoke(strippedBlock, strippedState);
                            links.add(prefix + ids.get(strippedBlock) + "\t" + strippedMetadata);
                        }
                    }
                    if (metadata == encoded && carvableType.isInstance(block)) {
                        int index = (int) getVariationIndex.invoke(block, state);
                        Object variation = getVariation.invoke(block, index);
                        if (variation != null) {
                            chisels.add(prefix + getPath.invoke(variation));
                        }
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
        Files.write(output.resolveSibling("debarked-logs.tsv"), links, StandardCharsets.UTF_8);
        Files.write(output.resolveSibling("fluids.tsv"), fluids, StandardCharsets.UTF_8);
        Files.write(output.resolveSibling("chisel.tsv"), chisels, StandardCharsets.UTF_8);
        Files.write(output, rows, StandardCharsets.UTF_8);
        // The opt-in scan terminates before opening the diagnostic server's world.
        FMLCommonHandler.instance().exitJava(0, false);
    }

    private static MethodHandle method(Class<?> owner, String name, Class<?> result, Class<?>... args)
            throws NoSuchMethodException, IllegalAccessException {
        return MethodHandles.publicLookup().findVirtual(owner, name, MethodType.methodType(result, args));
    }
}
