#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

from openstackclient.tests.functional.image import base


class CacheTests(base.BaseImageTests):
    """Functional tests for Cache commands"""

    def test_cached_image_clean_and_prune(self):
        """Test cached image clean and prune against a live Glance cache."""
        self.openstack('cached image clean')

        prune_output = self.openstack(
            'cached image prune',
            parse_output=True,
        )
        self.assertIn('Total Files Pruned', prune_output)
        self.assertIn('Total Bytes Pruned', prune_output)
        self.assertIsInstance(prune_output['Total Files Pruned'], int)
        self.assertIsInstance(prune_output['Total Bytes Pruned'], int)
        self.assertGreaterEqual(prune_output['Total Files Pruned'], 0)
        self.assertGreaterEqual(prune_output['Total Bytes Pruned'], 0)

    def test_cached_image(self):
        """Test cached image queue and clear."""
        # Queue requires an active image. Creating a new image is not
        # reliable across Glance backends, so reuse an existing one.
        images = self.openstack(
            'image list --status active',
            parse_output=True,
        )
        if not images:
            self.skipTest('No active images available to queue for caching')
        image_id = images[0]['ID']

        # Register cleanup for the cache entry only; do not delete the image
        self.addCleanup(
            self.openstack, 'cached image delete ' + image_id, fail_ok=True
        )

        # Queue image for caching
        self.openstack('cached image queue ' + image_id)

        # Verify queuing worked
        cache_output = self.openstack('cached image list', parse_output=True)
        self.assertIsInstance(cache_output, list)
        image_ids = [img['ID'] for img in cache_output]
        self.assertIn(image_id, image_ids)

        # Clear cached images
        self.openstack('cached image clear')

        # Verify clearing worked
        output = self.openstack('cached image list', parse_output=True)
        if output:
            image_ids = [img['ID'] for img in output]
            self.assertNotIn(image_id, image_ids)
