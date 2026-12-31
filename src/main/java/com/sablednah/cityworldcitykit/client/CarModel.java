package com.sablednah.cityworldcitykit.client;

import java.util.List;

import com.sablednah.cityworldcitykit.CityKitMod;
import com.sablednah.cityworldcitykit.entity.CarEntity;

import net.minecraft.client.model.HierarchicalModel;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.resources.ResourceLocation;

/**
 * The car: the body of CityWorld: Cyberpunk's Commuter hover car with its lift pads taken off and four wheels put
 * on (CarMeshes, written by scripts/gen_kit.py from the Blockbench export in art/models/commuter). Its glass is a
 * second model drawn see-through over the first, so its riders are seen through it and not cut out by it. Its
 * front is -z. The wheels are parts of their own, turned about their axles by how far the car has gone.
 */
public class CarModel extends HierarchicalModel<CarEntity> {

    private static final ResourceLocation ID = ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, "car");
    private static final ResourceLocation VAN = ResourceLocation.fromNamespaceAndPath(CityKitMod.MODID, "van");
    public static final ModelLayerLocation BODY = new ModelLayerLocation(ID, "main"), GLASS = new ModelLayerLocation(ID, "glass");
    /** The van's: the parked van's boxes on the same wheels. */
    public static final ModelLayerLocation VAN_BODY = new ModelLayerLocation(VAN, "main"), VAN_GLASS = new ModelLayerLocation(VAN, "glass");

    /** The wheels' names in the body's mesh (the same four in scripts/gen_kit.py). */
    private static final List<String> WHEELS = List.of("wheel_front_left", "wheel_front_right", "wheel_rear_left",
            "wheel_rear_right");

    /** The wheels of this layer: four for the body, none for the glass. */
    private final List<ModelPart> wheels;

    private final ModelPart root;

    public CarModel(ModelPart root) {
        this.root = root;
        wheels = WHEELS.stream().filter(root::hasChild).map(root::getChild).toList();
    }

    @Override
    public ModelPart root() {
        return root;
    }

    /** How far the wheels have turned, in radians (CarEntity.spin): read before each drawing. */
    private float spin;

    @Override
    public void prepareMobModel(CarEntity car, float limbSwing, float limbSwingAmount, float partialTick) {
        spin = car.spin(partialTick);
    }

    @Override
    public void setupAnim(CarEntity car, float limbSwing, float limbSwingAmount, float ageInTicks, float headYaw, float headPitch) {
        // a turn about a wheel's axle that carries its top toward the car's nose: rolling forward
        for (ModelPart wheel : wheels)
            wheel.xRot = spin;
    }
}
