package com.sablednah.cityworldcitykit;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.sablednah.cityworldcitykit.atm.Atm;
import com.sablednah.cityworldcitykit.block.CoffeeMachineBlock;
import com.sablednah.cityworldcitykit.fluid.Chemicals;
import com.sablednah.cityworldcitykit.platform.DeferredHolder;
import com.sablednah.cityworldcitykit.platform.DeferredRegister;
import com.sablednah.cityworldcitykit.platform.EntityAttributeCreationEvent;
import com.sablednah.cityworldcitykit.platform.FMLCommonSetupEvent;
import com.sablednah.cityworldcitykit.platform.IEventBus;
import com.sablednah.cityworldcitykit.platform.RegisterEvent;
import com.sablednah.cityworldcitykit.platform.RegisterPayloadHandlersEvent;
import com.sablednah.cityworldcitykit.platform.SpawnEggDispensing;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.registry.LandPathNodeTypesRegistry;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.pathfinder.PathType;

/**
 * CityWorld: City Kit: the blocks, furniture, road materials, signs and vehicles that make a CityWorld city look
 * like a city, in one mod (owner's brief, 2026-12-26: "So one pack can do that we've used many packs for. But should
 * work alongside them to").
 *
 * <p><b>The rule this mod is built by</b>, as CityWorld: Cyberpunk is: the blocks and the car are the mod's own,
 * but where they stand in a city goes through CityWorld's PUBLIC hooks only, the datapack in this jar (block pools,
 * the road kit's tags, a road kind, a vehicle file, a spawn file). Nothing here imports CityWorld's code. Unlike
 * Cyberpunk, the kit is no world type and has no look of its own: its data is for every CityWorld world.</p>
 *
 * <p>This is the Fabric line's own entry point. The classes of platform/ carry NeoForge's names and shapes, so the rest of
 * the mod is the NeoForge line's with other imports (scripts/fabric.py); what NeoForge would post to them is posted here.</p>
 */
public class CityKitMod implements ModInitializer {

    public static final String MODID = "cityworld_citykit";
    public static final Logger LOGGER = LogUtils.getLogger();

    private static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MODID);

    /**
     * Everything, in the order scripts/gen_kit.py registers it (the kit's own table: roads, the street, rooms; then
     * what came from CityWorld: Cyberpunk, in that mod's own tab order), then the car, the van and the trains.
     */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> TAB = TABS.register("blocks",
            () -> FabricItemGroup.builder()
                    .title(Component.translatable("itemGroup." + MODID))
                    .icon(() -> new ItemStack(KitBlocks.ALL.get(0).get()))
                    .displayItems((parameters, output) -> {
                        KitBlocks.TAB.forEach(entry -> output.accept(entry.get()));
                        Chemicals.ALL.forEach(one -> output.accept(one.bucket().get()));
                        output.accept(KitEntities.CAR_ITEM.get());
                        output.accept(KitEntities.VAN_ITEM.get());
                        KitEntities.TRAIN_ITEMS.values().forEach(item -> output.accept(item.get()));
                    })
                    .build());

    @Override
    public void onInitialize() {
        readOptions();
        // the settings file is read again as a world starts and at /reload (NeoForge does when the file changes)
        ServerLifecycleEvents.SERVER_STARTING.register(server -> readOptions());
        ServerLifecycleEvents.END_DATA_PACK_RELOAD.register((server, resources, done) -> readOptions());
        LOGGER.info("CityWorld: City Kit {} initialising", BuildInfo.describe());
        IEventBus modEventBus = new IEventBus();
        KitEntities.init(modEventBus); // (its car item joins the items below)
        Chemicals.init(modEventBus); // (their blocks and buckets join the blocks and items below)
        KitBlocks.BLOCKS.register(modEventBus);
        KitBlocks.ITEMS.register(modEventBus);
        KitBlockEntities.TYPES.register(modEventBus);
        KitItems.COMPONENTS.register(modEventBus);
        TABS.register(modEventBus);
        RegisterEvent.all(modEventBus);

        // cabinets and lockers are bins by another shape: the bin's block entity takes them as its own
        KitBlocks.STORAGE.forEach(block -> KitBlockEntities.BIN.get().addSupportedBlock(block.get()));
        // a coffee machine's inside is the game's own brewing stand: hoppers, pipes and comparators find it as one
        KitBlocks.ALL.forEach(block -> {
            if (block.get() instanceof CoffeeMachineBlock machine)
                BlockEntityType.BREWING_STAND.addSupportedBlock(machine);
        });
        modEventBus.post(new EntityAttributeCreationEvent());
        modEventBus.post(new FMLCommonSetupEvent());
        // what NeoForge does by itself for a mod's spawn eggs, and for a creature's way round a liquid
        SpawnEggDispensing.register(KitEntities.CAR_ITEM.get());
        SpawnEggDispensing.register(KitEntities.VAN_ITEM.get());
        Chemicals.ALL.forEach(one -> LandPathNodeTypesRegistry.register(one.block().get(), PathType.WATER, PathType.WATER_BORDER));
        Atm.register(new RegisterPayloadHandlersEvent());
    }

    private static void readOptions() {
        KitOptions.SPEC.load(MODID + "-common.toml");
    }
}
