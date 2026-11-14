# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

"""Common helpers for object storage commands."""

import os
from typing import BinaryIO
import urllib.parse

from openstack.object_store import v1 as object_store_v1


def get_account_id(client: object_store_v1.Proxy) -> str:
    """Extract the Swift account ID from the object-store endpoint."""
    endpoint = urllib.parse.urlparse(client.get_endpoint() or '')
    return endpoint.path.split('/')[-1]


def save_object(
    client: object_store_v1.Proxy,
    container: str,
    obj: str,
    filename: str | None = None,
    *,
    stdout: BinaryIO | None = None,
) -> None:
    filename = filename or obj
    chunks = client.stream_object(
        obj,
        container=container,
        chunk_size=64 * 1024,
    )
    if filename == '-':
        if stdout is None:
            raise ValueError('A binary stdout stream is required')
        # Do not close stdout: the command framework still owns it.
        for chunk in chunks:
            stdout.write(chunk)
        return

    directory = os.path.dirname(filename)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(filename, 'wb') as stream:
        for chunk in chunks:
            stream.write(chunk)
