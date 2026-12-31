package com.sablednah.cityworldcitykit.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.sablednah.cityworldcitykit.platform.Swimming;

import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.vehicle.boat.AbstractBoat;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.FluidState;

/** A boat floats on the mod's liquids. */
@Mixin(AbstractBoat.class)
abstract class AbstractBoatMixin {

    @WrapOperation(method = { "getWaterLevelAbove", "checkInWater", "isUnderwater", "checkFallDamage" }, require = 4,
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/material/FluidState;is(Lnet/minecraft/tags/TagKey;)Z"))
    private boolean citykit$floats(FluidState at, TagKey<Fluid> water, Operation<Boolean> is) {
        return is.call(at, water) || at.is(Swimming.CHEMICALS);
    }

    @ModifyExpressionValue(method = "canAddPassenger", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/vehicle/boat/AbstractBoat;isEyeInFluid(Lnet/minecraft/tags/TagKey;)Z"))
    private boolean citykit$sunk(boolean underWater) {
        return underWater || Swimming.under((AbstractBoat) (Object) this);
    }
}
