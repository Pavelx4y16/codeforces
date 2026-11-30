import aiohttp


def with_session(async_function):
    async def _inner(*args, session=None, **kwargs):
        if session:
            return await async_function(*args, **kwargs, session=session)

        # aiohttp does not read HTTP_PROXY/HTTPS_PROXY unless trust_env is enabled.
        async with aiohttp.ClientSession(trust_env=True) as session:
            return await async_function(*args, **kwargs, session=session)
    return _inner
