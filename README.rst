trackio local
#############

This is `Trackio <https://github.com/gradio-app/trackio>`_,
containerized with Docker to make self-hosting a Trackio server simple.

All this does is:

- ``Dockerfile``: install the trackio python package: ``pip install trackio[mcp]``
- ``docker-compose.yml``: provide the ``trackio`` service, which is just::

    trackio show --host=0.0.0.0 --mcp-server --no-footer


Set it up
---------

Clone the repo::

    git clone --depth=1 https://github.com/evdcush/trackio-docker-server.git && \
    cd trackio-docker-server


Make the ``data`` directory to which run data is saved::

    mkdir -p data/trackio;
    mkdir -p data/workspace


(*optional*)  Make the ``.env`` file::

    cp .env.example .env


Wherever you use your trackio, simply point to your server, e.g.::

    http://127.0.0.1:7860

Or, if another docker service is logging to trackio::

    http://trackio:7860

