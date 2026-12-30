package com.sablednah.cityworldcitykit.block;

import java.util.HashMap;
import java.util.Map;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The rail round a landing or along the edge of an upper floor: a handrail on balusters along each EDGE of its cell
 * whose property is true ({@code north}, {@code south}, {@code east}, {@code west}; not arms from the middle, as a
 * fence has). Rails on the same edge of cells in a row read as one run. CityWorld finds it by name from a stair
 * ({@code <wood>_<style>_stairs} to {@code <wood>_<style>_balcony}) and sets the one edge toward the stairwell's
 * opening. A player places it on the far edge of the cell they aim at, and a second one into the same cell adds
 * another edge.
 */
public class LandingRailBlock extends Block {

    public static final MapCodec<LandingRailBlock> CODEC = simpleCodec(LandingRailBlock::new);
    public static final BooleanProperty NORTH = BlockStateProperties.NORTH, SOUTH = BlockStateProperties.SOUTH,
            EAST = BlockStateProperties.EAST, WEST = BlockStateProperties.WEST;

    private final Map<BlockState, VoxelShape> outlines = new HashMap<>(), collisions = new HashMap<>();

    public LandingRailBlock(BlockBehaviour.Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(NORTH, false).setValue(SOUTH, false).setValue(EAST, false)
                .setValue(WEST, false));
        for (BlockState state : stateDefinition.getPossibleStates()) {
            VoxelShape outline = Shapes.empty(), collision = Shapes.empty();
            for (Direction d : Direction.Plane.HORIZONTAL)
                if (state.getValue(side(d))) {
                    outline = Shapes.or(outline, Turned.box(d, 0, 0, 0, 16, 16, 2));
                    collision = Shapes.or(collision, Turned.box(d, 0, 0, 0, 16, 24, 2)); // as high as a fence stops
                }
            // (with no edge at all, which only a command makes: a stub to break it by)
            outlines.put(state, outline.isEmpty() ? Block.box(6, 0, 6, 10, 4, 10) : outline);
            collisions.put(state, collision);
        }
    }

    private static BooleanProperty side(Direction d) {
        return PipeBlock.PROPERTY_BY_DIRECTION.get(d);
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(NORTH, SOUTH, EAST, WEST);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState there = context.getLevel().getBlockState(context.getClickedPos());
        BlockState state = there.is(this) ? there : defaultBlockState();
        return state.setValue(side(context.getHorizontalDirection()), true);
    }

    /** A second rail goes into the same cell where the edge its placer faces is still free. */
    @Override
    protected boolean canBeReplaced(BlockState state, BlockPlaceContext context) {
        return context.getItemInHand().is(asItem()) && !state.getValue(side(context.getHorizontalDirection()));
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        BlockState out = state;
        for (Direction d : Direction.Plane.HORIZONTAL)
            out = out.setValue(side(rotation.rotate(d)), state.getValue(side(d)));
        return out;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        BlockState out = state;
        for (Direction d : Direction.Plane.HORIZONTAL)
            out = out.setValue(side(mirror.mirror(d)), state.getValue(side(d)));
        return out;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return outlines.get(state);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return collisions.get(state);
    }
}
