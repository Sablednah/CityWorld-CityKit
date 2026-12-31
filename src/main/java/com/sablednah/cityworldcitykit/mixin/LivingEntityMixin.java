package com.sablednah.cityworldcitykit.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;
import com.sablednah.cityworldcitykit.block.MetalLadderBlock;
import com.sablednah.cityworldcitykit.platform.Swimming;

import net.minecraft.tags.FluidTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.FluidState;

/** How a living body moves in one of the mod's liquids: as in water with its eyes under, heavier while it stands in it. */
@Mixin(LivingEntity.class)
abstract class LivingEntityMixin {

    private LivingEntity citykit$self() {
        return (LivingEntity) (Object) this;
    }

    @ModifyExpressionValue(method = "shouldTravelInFluid", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;isInLiquid()Z"))
    private boolean citykit$travel(boolean inLiquid, @Local(argsOnly = true) FluidState at) {
        return inLiquid || at.is(Swimming.CHEMICALS) && Swimming.in(citykit$self());
    }

    @ModifyExpressionValue(method = "travelInFluid", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;isInWater()Z"))
    private boolean citykit$travelAsInWater(boolean inWater) {
        return inWater || Swimming.under(citykit$self());
    }

    /** The jump key held in one deeper than any water or lava about: up through it, by the way the game has for lava. */
    private boolean citykit$rises() {
        LivingEntity self = citykit$self();
        double depth = Swimming.depth(self);
        return depth > self.getFluidHeight(FluidTags.WATER) && depth > self.getFluidHeight(FluidTags.LAVA);
    }

    @ModifyExpressionValue(method = "aiStep", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;isInLava()Z"))
    private boolean citykit$rise(boolean inLava) {
        return inLava || citykit$rises();
    }

    @WrapOperation(method = "aiStep", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;getFluidHeight(Lnet/minecraft/tags/TagKey;)D"))
    private double citykit$riseFrom(LivingEntity self, TagKey<Fluid> liquid, Operation<Double> height) {
        return height.call(self, citykit$rises() ? Swimming.CHEMICALS : liquid);
    }

    @WrapOperation(method = "aiStep", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;isInShallowFluid(Lnet/minecraft/tags/TagKey;)Z"))
    private boolean citykit$riseFromShallow(LivingEntity self, TagKey<Fluid> liquid, Operation<Boolean> shallow) {
        return shallow.call(self, citykit$rises() ? Swimming.CHEMICALS : liquid);
    }

    /** (A magma cube has a leap of its own out of lava, and none out of these.) */
    @WrapOperation(method = "aiStep", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;jumpInLiquid(Lnet/minecraft/tags/TagKey;)V"))
    private void citykit$riseIn(LivingEntity self, TagKey<Fluid> liquid, Operation<Void> jump) {
        jump.call(self, liquid == FluidTags.LAVA && citykit$rises() ? Swimming.CHEMICALS : liquid);
    }

    /** An open trapdoor over the top of a ladder is climbed through: over one of the kit's as over the game's. */
    @WrapOperation(method = "trapdoorUsableAsLadder", at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/block/state/BlockState;is(Ljava/lang/Object;)Z"))
    private boolean citykit$ladder(BlockState below, Object asked, Operation<Boolean> is) {
        return is.call(below, asked) || asked == Blocks.LADDER && below.getBlock() instanceof MetalLadderBlock;
    }
}
