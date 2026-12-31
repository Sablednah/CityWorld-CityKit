package com.sablednah.cityworldcitykit.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.sablednah.cityworldcitykit.entity.TrainEntity;

import net.minecraft.world.entity.vehicle.AbstractMinecart;

/** A cart that takes passengers picks up any animal it meets: a train does not (TrainEntity.canBeRidden, which NeoForge asks). */
@Mixin(AbstractMinecart.class)
abstract class AbstractMinecartMixin {

    @ModifyExpressionValue(method = "tick", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/vehicle/AbstractMinecart;getMinecartType()Lnet/minecraft/world/entity/vehicle/AbstractMinecart$Type;"))
    private AbstractMinecart.Type citykit$picksUp(AbstractMinecart.Type type) {
        return (Object) this instanceof TrainEntity train && !train.canBeRidden() ? null : type;
    }
}
