package com.sablednah.cityworldcitykit.platform.client;

import com.sablednah.cityworldcitykit.platform.BaseFlowingFluid;
import com.sablednah.cityworldcitykit.platform.FluidType;

import net.fabricmc.fabric.api.client.render.fluid.v1.FluidRenderHandlerRegistry;
import net.fabricmc.fabric.api.client.render.fluid.v1.SimpleFluidRenderHandler;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.material.Fluid;

/** The step at which a liquid is given its look. */
public final class RegisterClientExtensionsEvent {

    public void registerFluidType(IClientFluidTypeExtensions look, FluidType type) {
        IClientFluidTypeExtensions.LOOKS.put(type, look);
        SimpleFluidRenderHandler drawn = new SimpleFluidRenderHandler(look.getStillTexture(), look.getFlowingTexture(),
                look.getTintColor());
        for (Fluid fluid : BuiltInRegistries.FLUID)
            if (fluid instanceof BaseFlowingFluid ours && ours.getFluidType() == type)
                FluidRenderHandlerRegistry.INSTANCE.register(fluid, drawn);
    }
}
