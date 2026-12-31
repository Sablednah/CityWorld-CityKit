package com.sablednah.cityworldcitykit.block;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.level.block.state.properties.StairsShape;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A wooden staircase for indoors that can carry its own banister: a stair in every way, with a handrail up its
 * left side, its right, both or neither. LEFT and RIGHT are as you climb. Only a straight flight the right way up
 * shows them. A player adds or takes off a rail by using any of the kit's banisters ({@link BanisterBlock}) on the
 * stair, on the side they want it; CityWorld stands the stair bare and a banister in the cell beside it.
 */
public class BanisterStairBlock extends StairBlock {

    public static final MapCodec<BanisterStairBlock> CODEC = RecordCodecBuilder.mapCodec(
            i -> i.group(BlockState.CODEC.fieldOf("base_state").forGetter(b -> b.baseState), propertiesCodec())
                    .apply(i, BanisterStairBlock::new));
    public static final BooleanProperty LEFT = BooleanProperty.create("left");
    public static final BooleanProperty RIGHT = BooleanProperty.create("right");

    private final Map<BlockState, VoxelShape> shapes = new ConcurrentHashMap<>();

    public BanisterStairBlock(BlockState base, BlockBehaviour.Properties properties) {
        super(base, properties);
        registerDefaultState(defaultBlockState().setValue(LEFT, false).setValue(RIGHT, false));
    }

    @Override
    public MapCodec<? extends StairBlock> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(LEFT, RIGHT);
    }

    private static boolean railed(BlockState state) {
        return state.getValue(HALF) == Half.BOTTOM && state.getValue(SHAPE) == StairsShape.STRAIGHT
                && (state.getValue(LEFT) || state.getValue(RIGHT));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        VoxelShape stairs = super.getShape(state, level, pos, context);
        if (!railed(state))
            return stairs;
        return shapes.computeIfAbsent(state, s -> {
            Direction facing = s.getValue(FACING);
            VoxelShape out = stairs;
            if (s.getValue(LEFT))
                out = Shapes.or(out, BanisterBlock.rail(facing, true));
            if (s.getValue(RIGHT))
                out = Shapes.or(out, BanisterBlock.rail(facing, false));
            return out;
        });
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = super.mirror(state, mirror);
        return mirror == Mirror.NONE ? out
                : out.setValue(LEFT, state.getValue(RIGHT)).setValue(RIGHT, state.getValue(LEFT));
    }

    @Override
    protected net.minecraft.world.ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
            InteractionHand hand, BlockHitResult hit) {
        if (!(stack.getItem() instanceof BlockItem item && item.getBlock() instanceof BanisterBlock))
            return net.minecraft.world.ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        if (!level.isClientSide()) {
            Direction left = state.getValue(FACING).getCounterClockWise();
            double across = (hit.getLocation().x - pos.getX() - 0.5) * left.getStepX()
                    + (hit.getLocation().z - pos.getZ() - 0.5) * left.getStepZ();
            level.setBlock(pos, state.cycle(across > 0 ? LEFT : RIGHT), Block.UPDATE_ALL);
            level.playSound(null, pos, SoundEvents.WOOD_PLACE, SoundSource.BLOCKS, 0.8F, 1.0F);
        }
        return net.minecraft.world.ItemInteractionResult.sidedSuccess(level.isClientSide());
    }
}
