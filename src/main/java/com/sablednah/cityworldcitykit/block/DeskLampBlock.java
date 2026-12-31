package com.sablednah.cityworldcitykit.block;


import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.BlockHitResult;

/** A desk's lamp (block/ClutterBlock): using it turns it on and off ({@code lit}; it is on when it is stood). */
public class DeskLampBlock extends ClutterBlock {

    public static final BooleanProperty LIT = BlockStateProperties.LIT;

    public DeskLampBlock(BlockBehaviour.Properties properties) {
        super(properties, 4.5, 0, 3, 11.5, 11, 13);
        registerDefaultState(defaultBlockState().setValue(LIT, true));
    }


    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(LIT);
    }

    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide()) {
            level.setBlock(pos, state.cycle(LIT), Block.UPDATE_ALL);
            level.playSound(null, pos, SoundEvents.LEVER_CLICK, SoundSource.BLOCKS, 0.3F, state.getValue(LIT) ? 0.5F : 0.6F);
        }
        return InteractionResult.sidedSuccess(level.isClientSide());
    }

    // 1.20.1: one use() for a block, with or without an item (compat/ItemInteractionResult)
    @Override
    public net.minecraft.world.InteractionResult use(BlockState state, net.minecraft.world.level.Level level, net.minecraft.core.BlockPos pos,
            net.minecraft.world.entity.player.Player player, net.minecraft.world.InteractionHand hand,
            net.minecraft.world.phys.BlockHitResult hit) {
        return hand == net.minecraft.world.InteractionHand.MAIN_HAND ? useWithoutItem(state, level, pos, player, hit)
                : net.minecraft.world.InteractionResult.PASS;
    }
}
