package com.sablednah.cityworldcitykit;

import com.sablednah.cityworldcitykit.atm.Atm;
import com.sablednah.cityworldcitykit.client.AtmScreen;
import com.sablednah.cityworldcitykit.client.CableRenderer;
import com.sablednah.cityworldcitykit.client.CarMeshes;
import com.sablednah.cityworldcitykit.client.CarModel;
import com.sablednah.cityworldcitykit.client.CarRenderer;
import com.sablednah.cityworldcitykit.client.ChemicalLooks;
import com.sablednah.cityworldcitykit.client.ClientOptions;
import com.sablednah.cityworldcitykit.client.LateGlass;
import com.sablednah.cityworldcitykit.client.TrainModel;
import com.sablednah.cityworldcitykit.client.TrainRenderer;
import com.sablednah.cityworldcitykit.entity.TrainEntity;
import com.sablednah.cityworldcitykit.platform.IEventBus;
import com.sablednah.cityworldcitykit.platform.NeoForge;
import com.sablednah.cityworldcitykit.platform.client.BlockLayers;
import com.sablednah.cityworldcitykit.platform.client.FMLClientSetupEvent;
import com.sablednah.cityworldcitykit.platform.client.RegisterClientExtensionsEvent;
import com.sablednah.cityworldcitykit.platform.client.RegisterClientPayloadHandlersEvent;
import com.sablednah.cityworldcitykit.platform.client.RegisterColorHandlersEvent;
import com.sablednah.cityworldcitykit.platform.client.RenderLevelStageEvent;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderers;
import net.minecraft.client.renderer.entity.NoopRenderer;

/**
 * The client half, Fabric's own entry point: the car's, the van's and the trains' renderers and meshes, the wires between
 * cable brackets, the cash machine's screen, the layer each block is drawn in and the steady-lights choice (which
 * platform/client/SteadyLights brings to the game). There is no settings screen on Fabric: the two files in config/.
 */
public class CityKitClient implements ClientModInitializer {

    @Override
    public void onInitializeClient() {
        readOptions();
        EntityRendererRegistry.register(KitEntities.CAR.get(), CarRenderer::car);
        EntityRendererRegistry.register(KitEntities.VAN.get(), CarRenderer::van);
        EntityRendererRegistry.register(KitEntities.SEAT.get(), NoopRenderer::new);
        for (var train : KitEntities.TRAINS.values())
            EntityRendererRegistry.register(train.get(), TrainRenderer::new);
        // a cable, a string of lights or a line of banners from a bracket to the one its block entity names
        BlockEntityRenderers.register(KitBlockEntities.CABLE.get(), context -> new CableRenderer());

        EntityModelLayerRegistry.registerModelLayer(CarModel.BODY, CarMeshes::body);
        EntityModelLayerRegistry.registerModelLayer(CarModel.GLASS, CarMeshes::glass);
        EntityModelLayerRegistry.registerModelLayer(CarModel.VAN_BODY, CarMeshes::vanBody);
        EntityModelLayerRegistry.registerModelLayer(CarModel.VAN_GLASS, CarMeshes::vanGlass);
        for (var kind : TrainEntity.Kind.values())
            EntityModelLayerRegistry.registerModelLayer(TrainModel.layer(kind), () -> TrainModel.mesh(kind));

        BlockLayers.init();
        IEventBus modEventBus = new IEventBus();
        ChemicalLooks.init(modEventBus);
        modEventBus.post(new RegisterClientExtensionsEvent());
        modEventBus.post(new FMLClientSetupEvent());
        modEventBus.post(new RegisterColorHandlersEvent.Item());
        // 1.21.1: a car's and a train's glass is drawn once every entity has been
        LateGlass.listen();
        WorldRenderEvents.AFTER_ENTITIES.register(
                context -> NeoForge.EVENT_BUS.post(new RenderLevelStageEvent(RenderLevelStageEvent.Stage.AFTER_ENTITIES)));

        // the server's "show this cash machine" message puts up its screen
        Atm.screen = AtmScreen::open;
        new RegisterClientPayloadHandlersEvent().all();
    }

    /** The client's own settings file: read as the game starts, and again whenever it loads its resources (F3+T). */
    public static void readOptions() {
        ClientOptions.SPEC.load(CityKitMod.MODID + "-client.toml");
        ClientOptions.changed();
    }
}
