import asyncio
import os
import random
import shutil
import sys
import time

from pyrogram import filters
from pyrogram.types import LinkPreviewOptions

import config
from YMusic import app
from YMusic.core import userbot
from YMusic.misc import SUDOERS
from YMusic.utils.queue import QUEUE, add_to_queue
from YMusic.utils.ytDetails import cookie_args, extract_video_id, searchYt

PLAY_COMMAND = ["P", "PLAY"]

PREFIX = config.PREFIX

RPREFIX = config.RPREFIX


async def ytdl(format: str, link: str):
    exe = shutil.which("yt-dlp")
    cmd = [exe] if exe else [sys.executable, "-m", "yt_dlp"]
    cmd += [*cookie_args(), "--geo-bypass", "-g", "-f", format, str(link)]
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
    except Exception as e:
        return 0, str(e)
    out = stdout.decode().strip()
    if out:
        return 1, out
    err = stderr.decode().strip()
    return 0, "\n".join(err.splitlines()[-3:]) if err else "yt-dlp returned no URL"


async def processReplyToMessage(message):
    msg = message.reply_to_message
    if msg.audio or msg.voice:
        m = await message.reply_text("Please wait... Downloading your song...")
        audio_original = await msg.download()
        input_filename = audio_original
        return input_filename, m
    return None


async def playWithLinks(link):
    if "&" in link:
        pass
    if "?" in link:
        pass

    return 0


@app.on_message((filters.command(PLAY_COMMAND, [PREFIX, RPREFIX])) & filters.group)
async def _aPlay(_, message):
    start_time = time.time()
    chat_id = message.chat.id
    if (message.reply_to_message) is not None:
        if message.reply_to_message.audio or message.reply_to_message.voice:
            input_filename, m = await processReplyToMessage(message)
            if input_filename is None:
                await message.reply_text(
                    "Please reply to an audio file or provide song name/yt link"
                )
                return
            await m.edit("Please wait... Playing your song in a while...")
            Status, Text = await userbot.playAudio(chat_id, input_filename)
            if Status == False:
                await m.edit(Text)
            else:
                if chat_id in QUEUE:
                    queue_num = add_to_queue(
                        chat_id,
                        message.reply_to_message.audio.title[:19],
                        message.reply_to_message.audio.duration,
                        message.reply_to_message.audio.file_id,
                        message.reply_to_message.link,
                    )
                    await m.edit(
                        f"# {queue_num}\n{message.reply_to_message.audio.title[:19]}\nYour song has been added to the queue!"
                    )
                    return
                finish_time = time.time()
                total_time_taken = str(int(finish_time - start_time)) + "s"
                await m.edit(
                    f"Playing your song\n\nSongName:- [{message.reply_to_message.audio.title[:19]}]({message.reply_to_message.link})\nDuration:- {message.reply_to_message.audio.duration}\nTime taken to play:- {total_time_taken}\n\n Powered by: @moonuserbot",
                    link_preview_options=LinkPreviewOptions(is_disabled=True),
                )
    elif (len(message.command)) < 2:
        await message.reply_text("PLease enter song name or yt link")
    else:
        m = await message.reply_text("Searching for your song")
        query = message.text.split(maxsplit=1)[1]
        video_id = extract_video_id(query)
        is_videoId = True if video_id is not None else False
        video_id = query if video_id is None else video_id
        try:
            title, duration, link = searchYt(video_id, is_videoId)
        except Exception as e:
            return await m.edit(f"Error:- <code>{e}</code>")
        if not title or not link:
            return await m.edit("No results found")
        await m.edit("Found the match... Downloading your song...")
        format = "bestaudio/best"
        resp, songlink = await ytdl(format, link)
        if resp == 0:
            await m.edit(f"❌ yt-dl issues detected\n\n» `{songlink}`")
        else:
            if chat_id in QUEUE:
                queue_num = add_to_queue(chat_id, title[:19], duration, songlink, link)
                await m.edit(
                    f"# {queue_num}\n{title[:19]}\nYour song has been added to the queue"
                )
                return
            # await asyncio.sleep(1)
            Status, Text = await userbot.playAudio(chat_id, songlink)
            if Status == False:
                await m.edit(Text)
            if duration is None:
                duration = "Playing From LiveStream"
            add_to_queue(chat_id, title[:19], duration, songlink, link)
            finish_time = time.time()
            total_time_taken = str(int(finish_time - start_time)) + "s"
            await m.edit(
                f"Playing your song\n\nSongName:- [{title[:19]}]({link})\nDuration:- {duration}\nTime taken to play:- {total_time_taken}",
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )


@app.on_message((filters.command(PLAY_COMMAND, [PREFIX, RPREFIX])) & SUDOERS)
async def _raPlay(_, message):
    start_time = time.time()
    if (message.reply_to_message) is not None:
        await message.reply_text("Currently this is not supported")
    elif (len(message.command)) < 3:
        await message.reply_text("You Forgot To Pass An Argument")
    else:
        m = await message.reply_text("Searching Your Query...")
        query = message.text.split(" ", 2)[2]
        msg_id = message.text.split(" ", 2)[1]
        try:
            title, duration, link = searchYt(query)
        except Exception as e:
            return await m.edit(f"Error:- <code>{e}</code>")
        if not title or not link:
            return await m.edit("No results found")
        await m.edit("Downloading...")
        format = "bestaudio/best"
        resp, songlink = await ytdl(format, link)
        if resp == 0:
            await m.edit(f"❌ yt-dl issues detected\n\n» `{songlink}`")
        else:
            Status, Text = await userbot.playAudio(msg_id, songlink)
            if Status == False:
                await m.edit(Text)
            if duration is None:
                duration = "Playing From LiveStream"
            finish_time = time.time()
            total_time_taken = str(int(finish_time - start_time)) + "s"
            await m.edit(
                f"Playing your song\n\nSongName:- [{title[:19]}]({link})\nDuration:- {duration}\nTime taken to play:- {total_time_taken}\n\n Powered by: @moonuserbot",
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
