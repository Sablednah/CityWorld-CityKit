package com.sablednah.cityworldcitykit.compat;

import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.properties.BlockSetType;

/** 1.20.1: a door set of the mod's own, for its doors of glass in a metal frame (a copper door's set on later lines). */
public final class Doors {

    private Doors() {
    }

    /** An iron door's sounds, but opened by hand. */
    public static final BlockSetType GLASS = BlockSetType.register(new BlockSetType("cityworld_citykit_glass", true, SoundType.METAL,
            SoundEvents.IRON_DOOR_CLOSE, SoundEvents.IRON_DOOR_OPEN, SoundEvents.IRON_TRAPDOOR_CLOSE, SoundEvents.IRON_TRAPDOOR_OPEN,
            SoundEvents.METAL_PRESSURE_PLATE_CLICK_OFF, SoundEvents.METAL_PRESSURE_PLATE_CLICK_ON, SoundEvents.STONE_BUTTON_CLICK_OFF,
            SoundEvents.STONE_BUTTON_CLICK_ON));
}
