package com.sablednah.cityworldcitykit;

import java.util.Optional;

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
import net.minecraft.server.packs.PackLocationInfo;
import net.minecraft.server.packs.PackSelectionConfig;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.PathPackResources;
import net.minecraft.server.packs.repository.BuiltInPackSource;
import net.minecraft.server.packs.repository.KnownPack;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
import net.neoforged.neoforge.event.AddPackFindersEvent;

/**
 * The client half: the car's, the van's and the trains' renderers and meshes, the wires between cable brackets, the cash machine's screen, the
 * settings screen and the steady-lights choice.
 */
@Mod(value = CityKitMod.MODID, dist = Dist.CLIENT)
public class CityKitClient {

    /** What the resource packs were last built with: steady lights or not. */
    private static volatile boolean steadyApplied;

    public CityKitClient(IEventBus modEventBus, ModContainer container) {
        modEventBus.addListener(EntityRenderersEvent.RegisterRenderers.class, event -> {
            event.registerEntityRenderer(KitEntities.CAR.get(), CarRenderer::car);
            event.registerEntityRenderer(KitEntities.VAN.get(), CarRenderer::van);
            event.registerEntityRenderer(KitEntities.SEAT.get(), NoopRenderer::new);
            for (var train : KitEntities.TRAINS.values())
                event.registerEntityRenderer(train.get(), com.sablednah.cityworldcitykit.client.TrainRenderer::new);
            // a cable, a string of lights or a line of banners from a bracket to the one its block entity names
            event.registerBlockEntityRenderer(KitBlockEntities.CABLE.get(), context -> new CableRenderer());
        });
        modEventBus.addListener(EntityRenderersEvent.RegisterLayerDefinitions.class, event -> {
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
        modEventBus.addListener(net.neoforged.neoforge.client.event.ModelEvent.RegisterGeometryLoaders.class,
                com.sablednah.cityworldcitykit.client.TurnedModel::register);
        // the server's "show this cash machine" message puts up its screen
        Atm.screen = AtmScreen::open;
        // Mods > CityWorld: City Kit > Config edits KitOptions and ClientOptions
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);

        // "Steady lights" (as CityWorld: Cyberpunk does it): the kit's blinking textures are swapped for still ones
        // by a resource pack inside this jar, laid over everything while the choice is on and gone when it is off;
        // the cable renderer reads the same choice for its strings of lights.
        container.registerConfig(ModConfig.Type.CLIENT, ClientOptions.SPEC);
        modEventBus.addListener(ModConfigEvent.Loading.class, event -> ClientOptions.changed());
        modEventBus.addListener(ModConfigEvent.Reloading.class, event -> {
            ClientOptions.changed();
            Minecraft minecraft = Minecraft.getInstance();
            minecraft.execute(() -> {
                if (ClientOptions.steady() != steadyApplied)
                    minecraft.reloadResourcePacks();
            });
        });
        modEventBus.addListener(AddPackFindersEvent.class, event -> {
            if (event.getPackType() != PackType.CLIENT_RESOURCES)
                return;
            var info = container.getModInfo();
            String id = "mod/" + CityKitMod.MODID + ":steady_lights";
            // (1.21.1: a mod file hands out a path into itself on this line, and a pack is read from the path)
            var folder = info.getOwningFile().getFile().findResource("resourcepacks/steady_lights");
            Pack pack = Pack.readMetaAndCreate(
                    new PackLocationInfo(id, Component.literal("CityWorld: City Kit steady lights"), PackSource.BUILT_IN,
                            Optional.of(new KnownPack("neoforge", id, info.getVersion().toString()))),
                    BuiltInPackSource.fromName(location -> new PathPackResources(location, folder)),
                    PackType.CLIENT_RESOURCES, new PackSelectionConfig(true, Pack.Position.TOP, true));
            if (pack == null) {
                CityKitMod.LOGGER.warn("The steady-lights resource pack is missing from the jar");
                return;
            }
            Pack hidden = pack.hidden();
            // asked afresh at every reload of the packs: there while the choice is on
            event.addRepositorySource(consumer -> {
                steadyApplied = ClientOptions.steady();
                if (steadyApplied)
                    consumer.accept(hidden);
            });
        });
    }
}
