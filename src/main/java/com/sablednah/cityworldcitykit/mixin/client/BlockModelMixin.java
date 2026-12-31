package com.sablednah.cityworldcitykit.mixin.client;

import org.spongepowered.asm.mixin.Mixin;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.sablednah.cityworldcitykit.client.TurnedModel;

import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.block.model.BlockElement;
import net.minecraft.client.renderer.block.model.BlockElementFace;
import net.minecraft.client.renderer.block.model.BlockModel;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.ModelState;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;

/** Bakes a face of a box that is turned freely, or that glows (client/TurnedModel). */
@Mixin(BlockModel.class)
abstract class BlockModelMixin {

    @WrapMethod(method = "bakeFace")
    private static BakedQuad citykit$bakeFace(BlockElement box, BlockElementFace face, TextureAtlasSprite sprite, Direction side,
            ModelState state, ResourceLocation name, Operation<BakedQuad> bake) {
        return TurnedModel.lit(box, bake.call(box, face, sprite, side, TurnedModel.state(box, state), name));
    }
}
