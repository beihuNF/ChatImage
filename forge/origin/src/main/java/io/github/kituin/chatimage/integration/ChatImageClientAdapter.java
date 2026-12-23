package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.systems.RenderSystem;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.IClientAdapter;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;

import static io.github.kituin.chatimage.ChatImage.CONFIG;
import static io.github.kituin.chatimage.ChatImage.MOD_ID;
import static io.github.kituin.chatimage.network.ChatImagePacket.loadFromServer;
import static io.github.kituin.chatimage.network.ChatImagePacket.sendFilePackets;
import static io.github.kituin.ChatImageCode.NetworkHelper.createFilePacket;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageClientAdapter implements IClientAdapter {
    @Override
    public int getTimeOut() {
        return CONFIG.timeout;
    }

    @Override
    public ChatImageFrame.TextureReader<#ResourceLocation#> loadTexture(InputStream image) throws IOException {
        #NativeImage# nativeImage = #NativeImage#.read(image);
        if (RenderSystem.isOnRenderThread()) {
            return registerTexture(nativeImage);
        }

        CompletableFuture<ChatImageFrame.TextureReader<#ResourceLocation#>> result = new CompletableFuture<>();
        Minecraft.getInstance().execute(() -> {
            try {
                result.complete(registerTexture(nativeImage));
            } catch (Throwable throwable) {
                result.completeExceptionally(throwable);
            }
        });

        try {
            return result.join();
        } catch (CompletionException exception) {
            nativeImage.close();
            throw new IOException("Failed to initialize dynamic image texture", exception.getCause());
        }
    }

    private ChatImageFrame.TextureReader<#ResourceLocation#> registerTexture(#NativeImage# nativeImage) {
        return new ChatImageFrame.TextureReader<>(
                Minecraft.getInstance().getTextureManager().register(MOD_ID + "/chatimage",
                        new DynamicTexture(nativeImage)),
                nativeImage.getWidth(),
                nativeImage.getHeight()
        );
    }

    @Override
    public void sendToServer(String url, File file, boolean isToServer) {
        if (isToServer) {
            List<String> bufs = createFilePacket(url, file);
            sendFilePackets(bufs);
        } else {
            loadFromServer(url);
        }
    }

    @Override
    public void checkCachePath() {
        File folder = new File(CONFIG.cachePath);
        if (!folder.exists()) {
            folder.mkdirs();
        }
    }

    @Override
    public int getMaxFileSize() {
        return CONFIG.MaxFileSize;
    }

    @Override
    public #MutableComponent# getProcessMessage(int i)  {
        return createTranslatableComponent("process.chatimage.message", i);
    }
}