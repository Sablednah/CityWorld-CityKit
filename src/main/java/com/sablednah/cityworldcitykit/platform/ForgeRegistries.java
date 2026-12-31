package com.sablednah.cityworldcitykit.platform;

import com.sablednah.cityworldcitykit.CityKitMod;

import net.minecraft.core.Registry;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.resources.ResourceKey;

/** The one registry the mod uses that is Forge's own. Here it is a name only: a {@link FluidType} is not registered. */
public final class ForgeRegistries {

    private ForgeRegistries() {
    }

    public static final class Keys {

        private Keys() {
        }

        public static final ResourceKey<Registry<FluidType>> FLUID_TYPES = ResourceKey
                .createRegistryKey(new ResourceLocation(CityKitMod.MODID, "fluid_type"));
    }
}
