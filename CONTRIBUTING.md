# Sharing workflows and plugins

To contribute a template, build it in Workflows and export the JSON.
Open the file and remove any private text. Test the import in a fresh project.
Fork the repository and add an entry to the templates array in
[web/catalog.json](web/catalog.json). Use a short name and copy the exported
nodes array. For example

```json
{
  "name": "Travel postcard",
  "nodes": [
    {"type": "brief", "text": "An electric ferry at sunrise."},
    {"type": "text", "from": 0, "text": "Describe the harbor in one sentence."},
    {"type": "writer", "from": 1}
  ]
}
```

The import file uses a top-level version number of 1 and a nodes array.
Input indices start at zero. Use only earlier text outputs as inputs.
Keep starter templates independent of optional plugins.

For a marketplace plugin, add a unique lowercase id, name and suffix to
the plugins array. Choose an id distinct from built-in step types. The suffix
is plain text. Do not include scripts, credentials or external dependencies.

Run the tests described in the README. Open a pull request against main
with an example, required providers and expected output. Submit original
material under Apache 2.0. Accepted entries ship with the next catalog update.
