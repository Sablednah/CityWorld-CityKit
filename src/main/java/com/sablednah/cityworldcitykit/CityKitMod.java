package com.sablednah.cityworldcitykit;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.sablednah.cityworldcitykit.atm.Atm;
import com.sablednah.cityworldcitykit.block.CoffeeMachineBlock;
import com.sablednah.cityworldcitykit.fluid.Chemicals;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.api.distmarker.Dist;
import com.sablednah.cityworldcitykit.compat.DeferredHolder;
import com.sablednah.cityworldcitykit.compat.DeferredRegister;

/**
 * CityWorld: City Kit: the blocks, furniture, road materials, signs and vehicles that make a CityWorld city look
 * like a city, in one mod (owner's brief, 2026-12-26: "So one pack can do that we've used many packs for. But should
 * work alongside them to").
 *
 * <p><b>The rule this mod is built by</b>, as CityWorld: Cyberpunk is: the blocks and the car are the mod's own,
 * but where they stand in a city goes through CityWorld's PUBLIC hooks only, the datapack in this jar (block pools,
 * the road kit's tags, a road kind, a vehicle file, a spawn file). Nothing here imports CityWorld's code. Unlike
 * Cyberpunk, the kit is no world type and has no look of its own: its data is for every CityWorld world.</p>
 */
@Mod(CityKitMod.MODID)
public class CityKitMod {

    public static final String MODID = "cityworld_citykit";
    public static final Logger LOGGER = LogUtils.getLogger();

    private static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MODID);

    /**
     * Everything, in the order scripts/gen_kit.py registers it (the kit's own table: roads, the street, rooms; then
     * what came from CityWorld: Cyberpunk, in that mod's own tab order), then the car, the van and the trains.
     */
    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> TAB = TABS.register("blocks",
            () -> CreativeModeTab.builder()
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

    // 1.20.1 (Forge 47): FML hands a mod's constructor nothing; the bus and the loading context are asked for. And a mod
    // has one @Mod class, so the client half is started from here (CityKitClient.init), on a client only.
    public CityKitMod() {
        IEventBus modEventBus = FMLJavaModLoadingContext.get().getModEventBus();
        ModLoadingContext.get().registerConfig(ModConfig.Type.COMMON, KitOptions.SPEC);
        LOGGER.info("CityWorld: City Kit {} initialising", BuildInfo.describe());
        KitEntities.init(modEventBus); // (its car item joins the items below)
        Chemicals.init(modEventBus); // (their blocks and buckets join the blocks and items below)
        KitBlocks.BLOCKS.register(modEventBus);
        KitBlocks.ITEMS.register(modEventBus);
        KitBlockEntities.TYPES.register(modEventBus);
        KitPaintings.PAINTINGS.register(modEventBus);
        // (cabinets and lockers are bins by another shape: the bin's block entity type names them itself here,
        // KitBlockEntities.BIN)
        // a coffee machine's inside is the game's own brewing stand: hoppers, pipes and comparators find it as one
        // (1.20.1: no event adds a block to the game's own type, so it is done as that event does it on later lines)
        modEventBus.addListener(net.minecraftforge.eventbus.api.EventPriority.NORMAL, false, FMLCommonSetupEvent.class, event -> event.enqueueWork(() -> {
            java.util.Set<net.minecraft.world.level.block.Block> stands = new java.util.HashSet<>(BlockEntityType.BREWING_STAND.validBlocks);
            KitBlocks.ALL.forEach(block -> {
                if (block.get() instanceof CoffeeMachineBlock machine)
                    stands.add(machine);
            });
            BlockEntityType.BREWING_STAND.validBlocks = stands;
        }));
        TABS.register(modEventBus);
        Atm.register();
        if (FMLEnvironment.dist == Dist.CLIENT)
            CityKitClient.init(modEventBus);
    }
}
