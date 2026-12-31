package com.sablednah.cityworldcitykit;

import java.util.function.Supplier;

import com.sablednah.cityworldcitykit.block.BinBlockEntity;
import com.sablednah.cityworldcitykit.block.CableBlockEntity;
import com.sablednah.cityworldcitykit.block.CupboardBlockEntity;
import com.sablednah.cityworldcitykit.block.OvenBlock;
import com.sablednah.cityworldcitykit.block.OvenBlockEntity;

import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import com.sablednah.cityworldcitykit.compat.DeferredRegister;

/** The mod's block entities. (From CityWorld: Cyberpunk.) */
public final class KitBlockEntities {

    private KitBlockEntities() {
    }

    public static final DeferredRegister<BlockEntityType<?>> TYPES = DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE,
            CityKitMod.MODID);

    /**
     * Where a bracket's wires go: CityWorld writes it when it slings a cable (a spawn file's "run": "span"), a
     * player's cable spool adds to it, and the client's renderer draws the wire. The plain bracket, the one whose
     * wire carries bulbs and the one whose wire carries banners share it: the renderer asks which block it is.
     */
    public static final Supplier<BlockEntityType<CableBlockEntity>> CABLE = TYPES.register("cable",
            () -> BlockEntityType.Builder.of(CableBlockEntity::new, KitBlocks.CABLE_BRACKET.get(),
                    KitBlocks.FESTOON_BRACKET.get(), KitBlocks.BANNER_BRACKET.get()).build(null));

    /**
     * A garbage can's or a dumpster's contents (one type: the block says how big). The cabinets and lockers are
     * bins by another shape, and are its own too (1.20.1: named here, there being no event to add them by).
     */
    public static final Supplier<BlockEntityType<BinBlockEntity>> BIN = TYPES.register("bin",
            () -> BlockEntityType.Builder.of(BinBlockEntity::new, java.util.stream.Stream.concat(
                    java.util.stream.Stream.of(KitBlocks.GARBAGE_CAN.get(), KitBlocks.DUMPSTER.get()),
                    KitBlocks.STORAGE.stream().map(com.sablednah.cityworldcitykit.compat.DeferredBlock::get)).toArray(Block[]::new))
                    .build(null));

    /** Every block of the mod that is of a kind (its class, or an interface it has): the blocks are registered first. */
    private static Block[] blocksOf(Class<?> kind) {
        java.util.Set<Block> blocks = new java.util.HashSet<>();
        KitBlocks.ALL.forEach(block -> {
            if (kind.isInstance(block.get()))
                blocks.add(block.get());
        });
        return blocks.toArray(Block[]::new);
    }

    /**
     * What is in a kitchen unit, a wall cupboard, a bathroom cabinet, a fridge-freezer, a filing cabinet: every
     * block that says it holds things (CupboardBlockEntity.Holder), each as big as it says.
     */
    public static final Supplier<BlockEntityType<CupboardBlockEntity>> CUPBOARD = TYPES.register("cupboard",
            () -> BlockEntityType.Builder.of(CupboardBlockEntity::new, blocksOf(CupboardBlockEntity.Holder.class)).build(null));

    /** An oven's inside: the game's furnace entity, cooking the smoker's recipes. */
    public static final Supplier<BlockEntityType<OvenBlockEntity>> OVEN = TYPES.register("oven",
            () -> BlockEntityType.Builder.of(OvenBlockEntity::new, blocksOf(OvenBlock.class)).build(null));
}
