package com.sablednah.cityworldcitykit.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.sablednah.cityworldcitykit.CityKitMod;
import com.sablednah.cityworldcitykit.entity.CarEntity;
import com.sablednah.cityworldcitykit.entity.VanEntity;

import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;

/** Draws the car, or the van: its body and wheels in its paint, then its windows see-through over them. */
public class CarRenderer extends MobRenderer<CarEntity, CarRenderer.State, CarModel> {

    public static class State extends LivingEntityRenderState {
        /** How far the wheels have turned, in radians (CarEntity.spin). */
        float spin;
        /** The picture its body is drawn with. */
        Identifier paint = PAINT;
    }

    /** The car's one paint and its glass (both written by scripts/gen_kit.py); a van's are by its paint's name. */
    private static final Identifier PAINT = Identifier.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/commuter_red.png");
    private static final Identifier GLASS = Identifier.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/commuter_glass.png");

    private static final Identifier VAN_GLASS = Identifier.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/van_glass.png");

    private CarRenderer(EntityRendererProvider.Context context, ModelLayerLocation body, ModelLayerLocation glass, Identifier panes) {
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
     * whoever sits in the car is seen through the glass and not cut out by it.
     */
    private static class Glass extends RenderLayer<State, CarModel> {
        private final CarModel model;
        private final Identifier panes;

        Glass(RenderLayerParent<State, CarModel> parent, CarModel model, Identifier panes) {
            super(parent);
            this.model = model;
            this.panes = panes;
        }

        @Override
        public void submit(PoseStack pose, SubmitNodeCollector collector, int light, State state, float yRot, float xRot) {
            if (state.isInvisible)
                return;
            // (this pass of the game's because it writes no depth: water, ice and stained glass are drawn after it, and with
            // entityTranslucent none of them was to be seen through a window)
            collector.order(1).submitModel(model, state, pose, RenderTypes.entityNoOutline(panes), light,
                    LivingEntityRenderer.getOverlayCoords(state, 0.0F), -1, null, state.outlineColor, null);
        }
    }

    @Override
    public State createRenderState() {
        return new State();
    }

    @Override
    public void extractRenderState(CarEntity car, State state, float partialTick) {
        super.extractRenderState(car, state, partialTick);
        state.spin = car.spin(partialTick);
        state.paint = car instanceof VanEntity van
                ? Identifier.fromNamespaceAndPath(CityKitMod.MODID, "textures/entity/car/van_" + van.paint() + ".png") : PAINT;
    }

    @Override
    public Identifier getTextureLocation(State state) {
        return state.paint;
    }

    @Override
    protected float getFlipDegrees() {
        return 0.0F; // a machine does not keel over
    }
}
