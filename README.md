# codeforces
Project for DL.GSU.BY
Production URL: http://dl.gsu.by/codeforces/
GitHub URL: https://github.com/Pavelx4y16/codeforces/
DL GitHub URL: https://dl-git.gsu.by/
DL Docker Hub: https://dl-git.gsu.by/DL/-/packages/container/codeforces/latest

## Shareable table view URL

The table view can be configured with URL parameters. For example:

```text
http://dl.gsu.by/codeforces/?region=mozyr&sort=fio&order=asc&fields=nick_name,grade
```

Supported parameters and values:

| Parameter | Supported values | Description |
| --- | --- | --- |
| `region` | `gomel`, `mozyr`, `svetlogorsk`, `oblast` | Selects the city or the complete regional list. |
| `sort` | `rating`, `fio`, `grade`, `date`, `rounds_number` | Selects the table sort field. |
| `order` | `asc`, `desc` | Sorts in ascending or descending order. |
| `fields` | `nick_name`, `last_round`, `school_name`, `grade` | Comma-separated list of additional columns to show. |

Default values are:

- `region=gomel`
- `sort=rating`
- `order=desc` for every sort field except `fio`, which defaults to `asc`
- all `fields` values listed above

The `fields` parameter may be empty (`fields=`) to hide all additional columns. Unknown values are ignored. If no recognized field remains, all additional columns are shown. Unknown values for the other parameters are replaced with their defaults.

## REST API

The main integration endpoint returns whether a student is in the current list:

```text
GET /codeforces/api/students/exists?DL_ID=123456
```

The response is a JSON boolean: `true` when the student is found and `false` otherwise.
`DL_ID` must contain exactly six digits. The OpenAPI specification is available at
[`docs/restapi/openapi.yaml`](docs/restapi/openapi.yaml); the `Students` section can
be added to the main REST API documentation at `dl.gsu.by`.

The existing `GET /codeforces/api/students` endpoint is preserved for backward
compatibility and returns the complete student list.

To run service locally:
1. Need to create Virtual Environment
2. Activate it with: source venv/bin/activate
3. Install packages: python3 -m pip install -r requirements/dev.txt

To deploy service on Production:
0. docker login dl-git.gsu.by
1. docker build --build-arg APP_REVISION="$(git rev-parse --short HEAD)" --build-arg APP_REVISION_DATE="$(git show -s --format=%cs HEAD)" -t dl-git.gsu.by/dl/codeforces:latest .
2. docker push dl-git.gsu.by/dl/codeforces:latest

Connect to Server:
3. ssh -p 2203 -i "path to private_rsa_key"
   E.g.: ssh -p 2203 -i ~/.ssh/dl_rsa psavastseika@gsu.by
4. run following alias, for rebuilding container on your latest pushed image: codeforces-update

Also, you have the following rights:
    1. You can run some docker commands (like ps, rm, images, start, stop, restart, etc.)
    2. You have an access to DB files: /var/lib/docker/volumes/infra_codeforces/_data
