package com.sablednah.cityworldcitykit;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.sablednah.cityworldcitykit.block.CoffeeMachineBlock;
import com.sablednah.cityworldcitykit.fluid.Chemicals;

import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CookingFuel;
import net.minecraft.world.level.block.entity.BlockEntityTypes;
import net.minecraft.world.level.storage.loot.providers.number.floats.ContextFloatProviders;
import net.minecraft.world.level.storage.loot.providers.number.ints.ContextIntProviders;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.event.BlockEntityTypeAddBlocksEvent;
import net.neoforged.neoforge.event.ModifyDefaultComponentsEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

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

    public CityKitMod(IEventBus modEventBus, ModContainer container) {
        // (26.3 calls LOCAL what was COMMON: this installation's own file, sent to nobody; it is cityworld_citykit-local.toml)
        container.registerConfig(ModConfig.Type.LOCAL, KitOptions.SPEC);
        LOGGER.info("CityWorld: City Kit {} initialising", BuildInfo.describe());
        KitEntities.init(modEventBus); // (its car item joins the items below)
        Chemicals.init(modEventBus); // (their blocks and buckets join the blocks and items below)
        KitBlocks.BLOCKS.register(modEventBus);
        KitBlocks.ITEMS.register(modEventBus);
        KitBlockEntities.TYPES.register(modEventBus);
        KitItems.COMPONENTS.register(modEventBus);
        // cabinets and lockers are bins by another shape: the bin's block entity takes them as its own
        modEventBus.addListener(BlockEntityTypeAddBlocksEvent.class, event -> KitBlocks.STORAGE
                .forEach(block -> event.modify(KitBlockEntities.BIN.get(), block.get())));
        // a coffee machine's inside is the game's own brewing stand: hoppers, pipes and comparators find it as one
        modEventBus.addListener(BlockEntityTypeAddBlocksEvent.class, event -> KitBlocks.ALL.forEach(block -> {
            if (block.get() instanceof CoffeeMachineBlock machine)
                event.modify(BlockEntityTypes.BREWING_STAND, machine);
        }));
        // 26.3: an item is fuel by a component of its own and no longer by a tag, so the wooden fence and its gate, fuel by
        // #wooden_fences and #fence_gates on the other lines, are given what the game's wooden fences have
        modEventBus.addListener(ModifyDefaultComponentsEvent.class, event -> KitBlocks.ALL.forEach(block -> {
            if (block.getId().getPath().startsWith("white_picket_fence"))
                event.modify(block.get(), (components, context, item) -> components.set(DataComponents.COOKING_FUEL,
                        new CookingFuel(ContextIntProviders.COOKING_TIME_WOOD_BLOCKS, ContextFloatProviders.COOKING_DEFAULT_SPEED_MULTIPLIER)));
        }));
        TABS.register(modEventBus);
        modEventBus.addListener(RegisterPayloadHandlersEvent.class, com.sablednah.cityworldcitykit.atm.Atm::register);
    }
}
