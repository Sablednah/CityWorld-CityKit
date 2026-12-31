package com.sablednah.cityworldcitykit.mixin.client;

import java.util.List;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.google.gson.JsonDeserializationContext;
import com.google.gson.JsonObject;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import com.sablednah.cityworldcitykit.client.TurnedModel;

import net.minecraft.client.renderer.block.model.BlockElement;
import net.minecraft.client.renderer.block.model.BlockModel;

/** The game's reader of models, asked for the boxes only the mod's own models have (client/TurnedModel). */
@Mixin(BlockModel.Deserializer.class)
abstract class BlockModelReaderMixin {

    @ModifyReturnValue(method = "getElements", at = @At("RETURN"))
    private List<BlockElement> citykit$boxes(List<BlockElement> read, JsonDeserializationContext context, JsonObject model) {
        return TurnedModel.read(model, context, read);
    }
}
