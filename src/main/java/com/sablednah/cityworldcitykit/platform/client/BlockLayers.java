package com.sablednah.cityworldcitykit.platform.client;

import java.util.Collection;
import java.util.List;
import java.util.Set;
import java.util.function.Function;
import java.util.function.Supplier;

import org.jetbrains.annotations.Nullable;

import com.sablednah.cityworldcitykit.CityKitMod;
import com.sablednah.cityworldcitykit.client.TurnedModel;

import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelModifier;
import net.fabricmc.fabric.api.renderer.v1.RendererAccess;
import net.fabricmc.fabric.api.renderer.v1.material.BlendMode;
import net.fabricmc.fabric.api.renderer.v1.material.RenderMaterial;
import net.fabricmc.fabric.api.renderer.v1.material.ShadeMode;
import net.fabricmc.fabric.api.renderer.v1.mesh.QuadEmitter;
import net.fabricmc.fabric.api.renderer.v1.model.ForwardingBakedModel;
import net.fabricmc.fabric.api.renderer.v1.model.ModelHelper;
import net.fabricmc.fabric.api.renderer.v1.render.RenderContext;
import net.fabricmc.fabric.api.util.TriState;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.Material;
import net.minecraft.client.resources.model.ModelBaker;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.client.resources.model.ModelState;
import net.minecraft.client.resources.model.UnbakedModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Draws each block in the layer its model names ({@link RenderLayers}). A block is all in one layer here, so where only a
 * part of it is glass (a car's windows) the block is solid and the glass is told by its model: its faces, one by one,
 * are drawn see-through. The same goes for a face that glows (client/TurnedModel has read which do), and an item drawn as
 * two models together, its body and its glass, is put together here (NeoForge's "composite").
 */
public final class BlockLayers {

    private BlockLayers() {
    }

    public static void init() {
        put(RenderLayers.CUTOUT, RenderType.cutout());
        put(RenderLayers.TRANSLUCENT, RenderType.translucent());
        ModelLoadingPlugin.register(plugin -> {
            plugin.modifyModelOnLoad().register((model, context) -> {
                List<String> parts = RenderLayers.TOGETHER.get(name(context.resourceId(), context.topLevelId()));
                return parts == null ? model : new Together(parts.stream().map(BlockLayers::id).toList());
            });
            plugin.modifyModelAfterBake().register(ModelModifier.WRAP_PHASE, (model, context) -> {
                String name = name(context.resourceId(), context.topLevelId());
                if (model == null || name.isEmpty() || model instanceof BothBaked)
                    return model;
                boolean pane = RenderLayers.PANES.contains(name);
                return pane || glows(model) ? new Face(model, pane) : model;
            });
        });
    }

    /** A model of the mod by its path (an item's too: item/...), or nothing: it is another's, or a block's state. */
    private static String name(@Nullable ResourceLocation id, @Nullable ModelResourceLocation top) {
        if (id != null)
            return id.getNamespace().equals(CityKitMod.MODID) ? id.getPath() : "";
        return top != null && top.id().getNamespace().equals(CityKitMod.MODID) && top.getVariant().equals(ModelResourceLocation.INVENTORY_VARIANT)
                ? "item/" + top.id().getPath() : "";
    }

    private static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, path);
    }

    private static void put(Set<String> blocks, RenderType layer) {
        for (String block : blocks)
            BlockRenderLayerMap.INSTANCE.putBlock(BuiltInRegistries.BLOCK.get(id(block)), layer);
    }

    /** Whether a face of it glows. (A model of several, by chance or by part, is asked for nothing: its models come here themselves.) */
    private static boolean glows(BakedModel model) {
        if (!model.isVanillaAdapter())
            return false;
        RandomSource dice = RandomSource.create(0);
        for (int side = 0; side <= ModelHelper.NULL_FACE_ID; side++)
            for (BakedQuad quad : model.getQuads(null, ModelHelper.faceFromIndex(side), dice))
                if (TurnedModel.glows(quad))
                    return true;
        return false;
    }

    /** A model whose faces are each told how to be drawn: see-through, or glowing. */
    private static final class Face extends ForwardingBakedModel {

        private final boolean pane;

        private Face(BakedModel model, boolean pane) {
            super(model);
            this.pane = pane;
        }

        @Override
        public boolean isVanillaAdapter() {
            return false; // (the game would draw a block all in one layer, and light every face as the place it is in is lit)
        }

        @Override
        public void emitBlockQuads(BlockAndTintGetter level, BlockState state, BlockPos pos, Supplier<RandomSource> dice, RenderContext context) {
            emit(state, dice, context, wrapped.useAmbientOcclusion() ? TriState.DEFAULT : TriState.FALSE);
        }

        @Override
        public void emitItemQuads(ItemStack stack, Supplier<RandomSource> dice, RenderContext context) {
            emit(null, dice, context, TriState.DEFAULT);
        }

        private void emit(@Nullable BlockState state, Supplier<RandomSource> dice, RenderContext context, TriState shade) {
            RenderMaterial how = RendererAccess.INSTANCE.getRenderer().materialFinder()
                    .shadeMode(ShadeMode.VANILLA).blendMode(pane ? BlendMode.TRANSLUCENT : BlendMode.DEFAULT).ambientOcclusion(shade).find();
            QuadEmitter emitter = context.getEmitter();
            for (int side = 0; side <= ModelHelper.NULL_FACE_ID; side++) {
                Direction cull = ModelHelper.faceFromIndex(side);
                // (a face's own light is among what it carries, and the brighter of that and the place's is drawn)
                for (BakedQuad quad : wrapped.getQuads(state, cull, dice.get()))
                    emitter.fromVanilla(quad, how, cull).emit();
            }
        }
    }

    /** Several models drawn as one item. */
    private record Together(List<ResourceLocation> parts) implements UnbakedModel {

        @Override
        public Collection<ResourceLocation> getDependencies() {
            return parts;
        }

        @Override
        public void resolveParents(Function<ResourceLocation, UnbakedModel> models) {
            parts.forEach(part -> models.apply(part).resolveParents(models));
        }

        @Override
        public BakedModel bake(ModelBaker baker, Function<Material, TextureAtlasSprite> sprites, ModelState state) {
            return new BothBaked(parts.stream().map(part -> baker.bake(part, state)).toList());
        }
    }

    /** (It hangs in a hand, stands in a frame and is named by its picture as the first of them.) */
    private static final class BothBaked extends ForwardingBakedModel {

        private final List<BakedModel> parts;

        private BothBaked(List<BakedModel> parts) {
            super(parts.get(0));
            this.parts = parts;
        }

        @Override
        public boolean isVanillaAdapter() {
            return false;
        }

        @Override
        public void emitItemQuads(ItemStack stack, Supplier<RandomSource> dice, RenderContext context) {
            parts.forEach(part -> part.emitItemQuads(stack, dice, context));
        }

        /** (For whoever draws items without Fabric's renderer: all of them, in the item's one layer.) */
        @Override
        public List<BakedQuad> getQuads(@Nullable BlockState state, @Nullable Direction side, RandomSource dice) {
            return parts.stream().flatMap(part -> part.getQuads(state, side, dice).stream()).toList();
        }
    }
}
