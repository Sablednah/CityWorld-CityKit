package com.sablednah.cityworldcitykit.platform.client;

import java.nio.file.Path;
import java.util.Optional;
import java.util.function.Consumer;

import com.sablednah.cityworldcitykit.CityKitClient;
import com.sablednah.cityworldcitykit.CityKitMod;
import com.sablednah.cityworldcitykit.client.ClientOptions;

import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.network.chat.Component;
import net.minecraft.server.packs.PackLocationInfo;
import net.minecraft.server.packs.PackSelectionConfig;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.PathPackResources;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.minecraft.server.packs.repository.RepositorySource;

/**
 * "Steady lights" (as CityWorld: Cyberpunk does it): the kit's blinking textures are swapped for still ones by a resource
 * pack inside this jar, laid over everything while the choice is on and gone when it is off. Asked afresh, the settings
 * file with it, each time the game loads its resources (F3+T does that by hand).
 */
public final class SteadyLights implements RepositorySource {

    @Override
    public void loadPacks(Consumer<Pack> packs) {
        CityKitClient.readOptions();
        if (!ClientOptions.steady())
            return;
        Optional<Path> inside = FabricLoader.getInstance().getModContainer(CityKitMod.MODID)
                .flatMap(mod -> mod.findPath("resourcepacks/steady_lights"));
        Pack pack = inside.isEmpty() ? null : Pack.readMetaAndCreate(
                new PackLocationInfo("mod/" + CityKitMod.MODID + ":steady_lights", Component.literal("CityWorld: City Kit steady lights"),
                        PackSource.BUILT_IN, Optional.empty()),
                new PathPackResources.PathResourcesSupplier(inside.get()), PackType.CLIENT_RESOURCES,
                new PackSelectionConfig(true, Pack.Position.TOP, true));
        if (pack == null)
            CityKitMod.LOGGER.warn("The steady-lights resource pack is missing from the jar");
        else
            packs.accept(pack);
    }
}
