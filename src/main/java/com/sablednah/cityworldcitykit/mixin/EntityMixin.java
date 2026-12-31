package com.sablednah.cityworldcitykit.mixin;

import java.util.HashSet;
import java.util.Set;

import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.sablednah.cityworldcitykit.platform.Swimming;

import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityFluidInteraction;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.FluidState;

/** The mod's liquids carry a body, and it swims in them (platform/Swimming). */
@Mixin(Entity.class)
abstract class EntityMixin {

    private Entity citykit$self() {
        return (Entity) (Object) this;
    }

    @Shadow
    @Final
    private EntityFluidInteraction fluidInteraction;

    /** (The liquids whose stream carries a body, looked for once a tick: water and lava, and here the mod's.) */
    @ModifyExpressionValue(method = "<clinit>", at = @At(value = "INVOKE", target = "Ljava/util/Set;of(Ljava/lang/Object;Ljava/lang/Object;)Ljava/util/Set;"))
    private static Set<TagKey<Fluid>> citykit$lookFor(Set<TagKey<Fluid>> liquids) {
        Set<TagKey<Fluid>> all = new HashSet<>(liquids);
        all.add(Swimming.CHEMICALS);
        return all;
    }

    @ModifyReturnValue(method = "updateFluidInteraction", at = @At("RETURN"))
    private boolean citykit$push(boolean inLiquid) {
        return Swimming.push(citykit$self(), fluidInteraction) || inLiquid;
    }

    @ModifyExpressionValue(method = "updateSwimming", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/Entity;isInWater()Z"))
    private boolean citykit$swimOn(boolean inWater) {
        return inWater || Swimming.in(citykit$self());
    }

    @ModifyExpressionValue(method = "updateSwimming", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/Entity;isUnderWater()Z"))
    private boolean citykit$startSwimming(boolean under) {
        return under || Swimming.under(citykit$self());
    }

    @WrapOperation(method = "updateSwimming", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/material/FluidState;is(Lnet/minecraft/tags/TagKey;)Z"))
    private boolean citykit$startSwimmingAt(FluidState at, TagKey<Fluid> water, Operation<Boolean> is) {
        return is.call(at, water) || at.is(Swimming.CHEMICALS);
    }

    @ModifyReturnValue(method = "isInShallowWater", at = @At("RETURN"))
    private boolean citykit$shallow(boolean shallow) {
        return shallow || Swimming.in(citykit$self()) && !Swimming.under(citykit$self());
    }

    @ModifyReturnValue(method = "isVisuallyCrawling", at = @At("RETURN"))
    private boolean citykit$crawling(boolean crawling) {
        return crawling && !Swimming.in(citykit$self());
    }

    @ModifyReturnValue(method = "canSpawnSprintParticle", at = @At("RETURN"))
    private boolean citykit$sprintDust(boolean dust) {
        return dust && !Swimming.in(citykit$self());
    }
}
