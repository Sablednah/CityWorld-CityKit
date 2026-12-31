package com.sablednah.cityworldcitykit;

import java.util.function.Supplier;

import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import com.sablednah.cityworldcitykit.platform.DeferredRegister;

/**
 * What an item of the mod remembers. One thing so far: a cable spool that has been used on a first bracket holds
 * where that bracket is until it is used on the second (block/CableSpoolItem; from CityWorld: Cyberpunk). The spool
 * itself is registered with every other item, in KitBlocks.
 */
public final class KitItems {

    private KitItems() {
    }

    public static final DeferredRegister.DataComponents COMPONENTS = DeferredRegister
            .createDataComponents(Registries.DATA_COMPONENT_TYPE, CityKitMod.MODID);

    /** Saved with the stack and sent to the client, so the spool is the same spool after a relog. */
    public static final Supplier<DataComponentType<BlockPos>> CABLE_START = COMPONENTS.registerComponentType("cable_start",
            builder -> builder.persistent(BlockPos.CODEC).networkSynchronized(BlockPos.STREAM_CODEC));
}
