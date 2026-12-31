package com.sablednah.cityworldcitykit;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.world.item.ItemStack;

/**
 * What an item of the mod remembers. One thing so far: a cable spool that has been used on a first bracket holds
 * where that bracket is until it is used on the second (block/CableSpoolItem; from CityWorld: Cyberpunk). The spool
 * itself is registered with every other item, in KitBlocks.
 */
public final class KitItems {

    private KitItems() {
    }

    /** 1.20.1: a key in the item's own tag, which is saved with the stack and sent to the client. */
    private static final String CABLE_START = "cable_start";

    /** Where the spool's cable starts, or null. */
    public static BlockPos cableStart(ItemStack stack) {
        return stack.getTag() != null && stack.getTag().contains(CABLE_START)
                ? NbtUtils.readBlockPos(stack.getTag().getCompound(CABLE_START)) : null;
    }

    /** The spool's cable starts there; null: nowhere any more. */
    public static void cableStart(ItemStack stack, BlockPos pos) {
        if (pos == null)
            stack.removeTagKey(CABLE_START);
        else
            stack.getOrCreateTag().put(CABLE_START, NbtUtils.writeBlockPos(pos));
    }
}
