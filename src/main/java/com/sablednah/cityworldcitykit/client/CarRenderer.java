package com.sablednah.cityworldcitykit.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.sablednah.cityworldcitykit.CityKitMod;
import com.sablednah.cityworldcitykit.entity.CarEntity;
import com.sablednah.cityworldcitykit.entity.VanEntity;

import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.resources.ResourceLocation;

/** Draws the car, or the van: its body and wheels in its paint, then its windows see-through over them. */
public class CarRenderer extends MobRenderer<CarEntity, CarModel> {

    /** The car's one paint and its glass (both written by scripts/gen_kit.py); a van's are by its paint's name. */
    private static final ResourceLocation PAINT = ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/commuter_red.png");
    private static final ResourceLocation GLASS = ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/commuter_glass.png");

    private static final ResourceLocation VAN_GLASS = ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/van_glass.png");

    private CarRenderer(EntityRendererProvider.Context context, ModelLayerLocation body, ModelLayerLocation glass, ResourceLocation panes) {
        super(context, new CarModel(context.bakeLayer(body)), 1.4F);
        addLayer(new Glass(this, new CarModel(context.bakeLayer(glass)), panes));
    }

    public static CarRenderer car(EntityRendererProvider.Context context) {
        return new CarRenderer(context, CarModel.BODY, CarModel.GLASS, GLASS);
    }

    public static CarRenderer van(EntityRendererProvider.Context context) {
        return new CarRenderer(context, CarModel.VAN_BODY, CarModel.VAN_GLASS, VAN_GLASS);
    }

    /**
     * The windows, see-through, as a layer of their own: a see-through model is drawn after every solid one, so
     * whoever sits in the car is seen through the glass and not cut out by it ({@link LateGlass}).
     */
    private static class Glass extends RenderLayer<CarEntity, CarModel> {
        private final CarModel model;
        private final ResourceLocation panes;

        Glass(RenderLayerParent<CarEntity, CarModel> parent, CarModel model, ResourceLocation panes) {
            super(parent);
            this.model = model;
            this.panes = panes;
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffers, int light, CarEntity car, float limbSwing, float limbSwingAmount,
                float partialTick, float ageInTicks, float headYaw, float headPitch) {
            if (!car.isInvisible())
                LateGlass.add(model, () -> {
                }, panes, pose, buffers, light, LivingEntityRenderer.getOverlayCoords(car, 0.0F));
        }
    }

    @Override
    public ResourceLocation getTextureLocation(CarEntity car) {
        return car instanceof VanEntity van
                ? ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/van_" + van.paint() + ".png") : PAINT;
    }

    @Override
    protected float getFlipDegrees(CarEntity car) {
        return 0.0F; // a machine does not keel over
    }
}
