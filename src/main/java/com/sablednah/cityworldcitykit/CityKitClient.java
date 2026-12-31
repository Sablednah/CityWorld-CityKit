package com.sablednah.cityworldcitykit;

import com.sablednah.cityworldcitykit.atm.Atm;
import com.sablednah.cityworldcitykit.client.AtmScreen;
import com.sablednah.cityworldcitykit.client.CableRenderer;
import com.sablednah.cityworldcitykit.client.CarMeshes;
import com.sablednah.cityworldcitykit.client.CarModel;
import com.sablednah.cityworldcitykit.client.CarRenderer;
import com.sablednah.cityworldcitykit.client.ChemicalLooks;
import com.sablednah.cityworldcitykit.client.ClientOptions;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.network.chat.Component;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.PathPackResources;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.minecraft.world.flag.FeatureFlagSet;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.event.config.ModConfigEvent;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.event.AddPackFindersEvent;

/**
 * The client half: the car's, the van's and the trains' renderers and meshes, the wires between cable brackets, the cash machine's screen, the
 * settings screen and the steady-lights choice.
 */
public final class CityKitClient {

    private CityKitClient() {
    }

    /** What the resource packs were last built with: steady lights or not. */
    private static volatile boolean steadyApplied;

    /** 1.20.1: called from the mod's one @Mod class, on a client only. */
    static void init(IEventBus modEventBus) {
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, EntityRenderersEvent.RegisterRenderers.class, event -> {
            event.registerEntityRenderer(KitEntities.CAR.get(), CarRenderer::car);
            event.registerEntityRenderer(KitEntities.VAN.get(), CarRenderer::van);
            event.registerEntityRenderer(KitEntities.SEAT.get(), NoopRenderer::new);
            for (var train : KitEntities.TRAINS.values())
                event.registerEntityRenderer(train.get(), com.sablednah.cityworldcitykit.client.TrainRenderer::new);
            // a cable, a string of lights or a line of banners from a bracket to the one its block entity names
            event.registerBlockEntityRenderer(KitBlockEntities.CABLE.get(), context -> new CableRenderer());
        });
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, EntityRenderersEvent.RegisterLayerDefinitions.class, event -> {
            event.registerLayerDefinition(CarModel.BODY, CarMeshes::body);
            event.registerLayerDefinition(CarModel.GLASS, CarMeshes::glass);
            event.registerLayerDefinition(CarModel.VAN_BODY, CarMeshes::vanBody);
            event.registerLayerDefinition(CarModel.VAN_GLASS, CarMeshes::vanGlass);
            for (var kind : com.sablednah.cityworldcitykit.entity.TrainEntity.Kind.values())
                event.registerLayerDefinition(com.sablednah.cityworldcitykit.client.TrainModel.layer(kind),
                        () -> com.sablednah.cityworldcitykit.client.TrainModel.mesh(kind));
        });
        ChemicalLooks.init(modEventBus);
        // 1.21.1: a car's and a train's glass is drawn once every entity has been
        com.sablednah.cityworldcitykit.client.LateGlass.listen();
        // 1.21.1: the car shells' boxes are turned as only the mod's own model loader can
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, net.minecraftforge.client.event.ModelEvent.RegisterGeometryLoaders.class,
                com.sablednah.cityworldcitykit.client.TurnedModel::register);
        // the server's "show this cash machine" message puts up its screen
        Atm.screen = AtmScreen::open;
        // (1.20.1: Forge has no config screen of its own to offer: KitOptions and ClientOptions are edited in
        // config/cityworld_citykit-common.toml and -client.toml, read again when a file changes)

        // "Steady lights" (as CityWorld: Cyberpunk does it): the kit's blinking textures are swapped for still ones
        // by a resource pack inside this jar, laid over everything while the choice is on and gone when it is off;
        // the cable renderer reads the same choice for its strings of lights.
        ModLoadingContext.get().registerConfig(ModConfig.Type.CLIENT, ClientOptions.SPEC);
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, ModConfigEvent.Loading.class, event -> ClientOptions.changed());
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, ModConfigEvent.Reloading.class, event -> {
            ClientOptions.changed();
            Minecraft minecraft = Minecraft.getInstance();
            minecraft.execute(() -> {
                if (ClientOptions.steady() != steadyApplied)
                    minecraft.reloadResourcePacks();
            });
        });
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, AddPackFindersEvent.class, event -> {
            if (event.getPackType() != PackType.CLIENT_RESOURCES)
                return;
            String id = "mod/" + CityKitMod.MODID + ":steady_lights";
            // (1.21.1 and older: a mod file hands out a path into itself, and a pack is read from the path. 1.20.1: hidden
            // from the resource pack screen by its info, as Forge hides a mod's own pack)
            var folder = ModList.get().getModFileById(CityKitMod.MODID).getFile().findResource("resourcepacks/steady_lights");
            if (!java.nio.file.Files.exists(folder)) {
                CityKitMod.LOGGER.warn("The steady-lights resource pack is missing from the jar");
                return;
            }
            Pack hidden = Pack.create(id, Component.literal("CityWorld: City Kit steady lights"), true,
                    name -> new PathPackResources(name, folder, true),
                    new Pack.Info(Component.literal("CityWorld: City Kit steady lights"), 15, 15, FeatureFlagSet.of(), true),
                    PackType.CLIENT_RESOURCES, Pack.Position.TOP, true, PackSource.BUILT_IN);
            // asked afresh at every reload of the packs: there while the choice is on
            event.addRepositorySource(consumer -> {
                steadyApplied = ClientOptions.steady();
                if (steadyApplied)
                    consumer.accept(hidden);
            });
        });
    }
}
