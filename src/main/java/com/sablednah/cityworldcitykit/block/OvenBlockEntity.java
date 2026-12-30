package com.sablednah.cityworldcitykit.block;

import com.sablednah.cityworldcitykit.KitBlockEntities;
import com.sablednah.cityworldcitykit.KitOptions;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.SmokerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.block.entity.AbstractFurnaceBlockEntity;
import net.minecraft.world.level.block.entity.FuelValues;
import net.minecraft.world.level.block.state.BlockState;

/**
 * An oven's inside: the game's furnace entity given the smoking recipes and the smoker's menu, as the game's own
 * SmokerBlockEntity is. A piece of fuel lasts the share of its furnace time that {@code rooms.ovenFuelShare} says
 * (a half as shipped, which is the smoker's).
 */
public class OvenBlockEntity extends AbstractFurnaceBlockEntity {

    public OvenBlockEntity(BlockPos pos, BlockState state) {
        super(KitBlockEntities.OVEN.get(), pos, state, RecipeType.SMOKING);
    }

    @Override
    protected Component getDefaultName() {
        return getBlockState().getBlock().getName();
    }

    @Override
    protected int getBurnDuration(FuelValues fuels, ItemStack stack) {
        return (int) (super.getBurnDuration(fuels, stack) * KitOptions.ovenFuelShare());
    }

    @Override
    protected AbstractContainerMenu createMenu(int id, Inventory inventory) {
        return new SmokerMenu(id, inventory, this, this.dataAccess);
    }
}
