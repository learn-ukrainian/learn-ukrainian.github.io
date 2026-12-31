# Rebuild the VESUM shadow from dict_uk

Use this procedure for the source pin in `scripts/config/vesum_source.lock.json`.
The historical field name `release_asset` is part of the activation receipt.
With `kind: source-build` its URL identifies the source tree. Its size and SHA-256
identify the **local compressed output**. A release URL cannot replace it.
Dictionary data remain CC BY-NC-SA 4.0. See the [permissions register](../../sources/permissions-register.md).

## Why a source build

The [v6.8.0 tag](https://github.com/brown-uk/dict_uk/tree/bcb5ccd9585a79dbbbb7c8c5e241adcd8a64f824)
expands to 6,980,672 analyses in 443,315 blocks. Its published file contains
6,970,759 analyses in 442,458 blocks. The difference predates the importer.

Rebuilding [the February tree](https://github.com/brown-uk/dict_uk/tree/6e7f0d499e71c7b6b666bae43b70d7b7e4abd212)
reproduced every released form and tag. Only four pairs differ, starting at
lines 184946, 401536, 759246 and 3227123. For Арабка, Білка, Вирва and Московка,
`geo-ukr-hydro.lst` and `geo-ukr-koatuu.lst` supply the same geographic analysis.
Only the latter has a comment. Upstream enumerates files in filesystem order
and `DictSorter.line_key` ignores comments, so tied rows exchange the comment.
This matters to the block parser because the header comment is inherited.
Keep original blocks intact and fail on hash drift.

The [22 intervening commits](https://github.com/brown-uk/dict_uk/compare/6e7f0d49...bcb5ccd9)
change the dictionary lists, vocatives and verb affixes. They also add `err` to
invalid entries, remove `up19`, map `up92` to `alt` and suppress `alt` on
`bad` and `slang`. In a zero-context diff, 108,810 removed lines pair with
added lines after accounting for those tags and tag order. The remaining
7,407 old and 17,320 new lines reflect changed source entries, rules and comments.
The comparison with the candidate starts at the **actual live snapshot**.

## Checks on the December candidate

Both independent expansions of `d97a9f1` produced 7,102,050 analyses in
452,145 blocks. The compressed and plain digests in the lock matched twice.
The compatibility view returns 6,757,466 rows. All seven probes on
[#15219](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/15219)
are clean. The only upstream output warning concerns an indented
`зрікшись`. Inspection preserves the marked and clean analyses separately
and the compatibility view returns one clean analysis.

Compare by spelling and multiset of analyses, ignoring shifted ordinals and
line numbers but keeping tags, comments and markers. Count a lemma as changed
when any of its analyses changes. A lost surface can still be present under
another reading when only one analysis was removed.

| Distinct keys | Added | Removed | Changed |
| --- | ---: | ---: | ---: |
| Lemmas | 9,580 | 109 | 23,573 |
| Forms | 84,770 | 1,681 | 76,108 |

Marker counts changed on 54,426 spellings. The compatibility view gained
80,201 spellings and lost 1,960. The handoff includes the full before/after
analyses, marker counts, source changes behind the losses and page-level
lookups. A change to a homograph calls for contextual review before editing
any lesson. The switch is a separate operator action.

## Expand twice

Start in the checkout root with an empty private `LU_TASK_SCRATCH` on local
storage. Use Bash, Git, curl, jq, tar, unzip, sha256sum, bzip2 1.0.8 and
Bubblewrap on x86-64 Linux. No host installation is required. Fetch and check
the tools before running upstream code. Only the extracted tree retains writes
after each sandbox exits. It has no network or access to the checkout,
home directory, dictionary stores or credentials.

The Gradle init script supplies a fixed offline classpath in place of dynamic
Maven resolution. Run the upstream prerequisites and then its `ExpandAll`
entry point separately to fit a 6 GiB worker. Only the indented output is
needed. The other Gradle outputs are the flat list, word list and statistics.

```bash
set -euo pipefail
lock=$PWD/scripts/config/vesum_source.lock.json
cd "${LU_TASK_SCRATCH:?}"
mkdir -p tools/jars tools/jdk
git clone --bare --single-branch --branch master --no-tags https://github.com/brown-uk/dict_uk.git source.git
jdk=$(jq -r '.build.jdk.version | join(".")' "$lock")
build=$(jq -r .build.jdk.build "$lock")
curl -fsSL "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-${jdk}%2B${build}/OpenJDK17U-jdk_x64_linux_hotspot_${jdk}_${build}.tar.gz" -o jdk.tar.gz
curl -fsSL https://services.gradle.org/distributions/gradle-9.2.1-bin.zip -o gradle.zip
fetch_jar() {
  path="$1/$2/$3/$2-$3.jar"
  curl -fsSL --retry 2 "https://repo.maven.apache.org/maven2/$path" -o "tools/jars/$2-$3.jar"
}
for v in 4.0.29 5.1.5; do
  for a in groovy groovy-swing groovy-cli-picocli; do fetch_jar org/apache/groovy "$a" "$v"; done
done
fetch_jar info/picocli picocli 4.7.7
fetch_jar commons-cli commons-cli 1.4
fetch_jar ch/qos/logback logback-classic 1.5.18
fetch_jar ch/qos/logback logback-core 1.5.18
fetch_jar org/slf4j slf4j-api 2.0.17
jq -r '.build.artifacts[] | "\(.sha256)  \(.path)"' "$lock" | sort > expected.sha256
sha256sum jdk.tar.gz gradle.zip tools/jars/*.jar | sort > downloaded.sha256
cmp expected.sha256 downloaded.sha256
tar -xzf jdk.tar.gz --strip-components=1 -C tools/jdk
unzip -q gradle.zip -d tools
cat > tools/pin.gradle <<'GRADLE'
allprojects {
  afterEvaluate {
    def jars = fileTree('/tools/jars') { include "groovy*-${groovyVersion}.jar", "commons-*.jar", "picocli-*.jar", "logback-*.jar", "slf4j-*.jar" }
    configurations.implementation.dependencies.clear()
    dependencies.add("implementation", jars)
    tasks.withType(GroovyCompile).configureEach { groovyClasspath = jars }
  }
}
GRADLE
isolate() {
  local tree=$1
  shift
  bwrap --die-with-parent --new-session --unshare-all --clearenv \
    --ro-bind /usr/bin /usr/bin --ro-bind /usr/lib /usr/lib --ro-bind /usr/lib64 /usr/lib64 \
    --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --dev /dev --proc /proc --tmpfs /tmp --dir /home --dir /home/builder \
    --ro-bind "$PWD/tools" /tools --bind "$PWD/$tree" /work --chdir /work \
    --setenv PATH /tools/jdk/bin:/bin --setenv JAVA_HOME /tools/jdk --setenv HOME /home/builder \
    --setenv LANG C.UTF-8 --setenv TZ UTC --setenv JAVA_TOOL_OPTIONS '-XX:ActiveProcessorCount=4 -Duser.home=/home/builder -Dfile.encoding=UTF-8' \
    "$@"
}
expand() {
  local tree=$1 commit=$2 groovy=$3
  mkdir "$tree"
  git -C source.git archive "$commit" | tar -xf - -C "$tree"
  isolate "$tree" /tools/gradle-9.2.1/bin/gradle --offline --no-daemon --no-configuration-cache \
    --max-workers=2 -I /tools/pin.gradle reverseAffix autogen
  isolate "$tree" /bin/bash -ec '
    cd out
    jars=(/tools/jars/{commons-*,logback-*,picocli-*,slf4j-*,groovy*-"$1"}.jar)
    IFS=:
    exec java -XX:+UseSerialGC -Xms256m -Xmx4760m \
      -cp "../build/classes/java/main:../build/classes/groovy/main:../build/resources/main:${jars[*]}" \
      org.dict_uk.expand.ExpandAll --aff ../data/affix --dict ../data/dict --indent --time
  ' _ "$groovy"
  sha256sum "$tree/out/dict_corp_vis.txt"
}
pin=$(jq -r .release_asset.upstream_commit "$lock")
for tree in new1 new2; do
  expand "$tree" "$pin" "$(jq -r .build.groovy "$lock")"
  echo "$(jq -r .build.text_sha256 "$lock")  $tree/out/dict_corp_vis.txt" | sha256sum -c
  bzip2 -9c "$tree/out/dict_corp_vis.txt" > "$tree.bz2"
  echo "$(jq -r .release_asset.sha256 "$lock")  $tree.bz2" | sha256sum -c
done
cmp new1.bz2 new2.bz2
```

To audit the historical comparison in the same shell, run
`expand tag bcb5ccd9585a79dbbbb7c8c5e241adcd8a64f824 4.0.29` and
`expand feb 6e7f0d499e71c7b6b666bae43b70d7b7e4abd212 4.0.29`.
The original [release file](https://github.com/brown-uk/dict_uk/releases/download/v6.8.0/dict_corp_vis.txt.bz2)
has SHA-256 `e33803783ac138e6f3af2cf0e9428ba146c0ecfda7f5c41fe83ae00c7af24be9`.
Decompress it with `bzip2 -dc` and use `diff -U0` against both expansions.

## Import and check

From the checkout root, with the project environment and a fresh output name,
run the following. The lock checks the parser and entry point, word normalizer,
compressed file, semantic digest, row and marker counts and fixture manifest.
The [original design](marker-preserving-reingest.md) describes the two views.

```bash
"$LU_PYTHON" -m scripts.rag.build_vesum_shadow --asset "$LU_TASK_SCRATCH/new2.bz2" \
  --output "$LU_TASK_SCRATCH/shadow.db" --fixture-manifest "$LU_TASK_SCRATCH/manifest.json"
cmp "$LU_TASK_SCRATCH/manifest.json" tests/fixtures/vesum_source_fixture_manifest.json
```

The independent evaluation freeze still reads its own v6.8.0 lock and parser.
That parser hashes the original builder as well. Scoring verifies its inert
copy in `archive/evidence/ua-eval-v0.1.1/build_vesum_shadow.py.txt` and fails
if the copy is missing or changed. Keep the historical fixture with that
provenance. On a future repin, regenerate
`tests/fixtures/vesum_source_fixture_manifest.json` from the candidate and
review the complete changes before accepting any new hashes.

## Monthly comparison

Atlas Grow uses its existing Monday schedule. On the first Monday UTC its
run summary includes one comparison of the pinned commit with fresh upstream
master, even on a runner without local databases. To reproduce it after the
clone above, run `"$LU_PYTHON" -m scripts.rag.build_vesum_shadow --check-upstream
"$LU_TASK_SCRATCH/source.git"` from the checkout root. Use a new clone
for each comparison. The comparison counts logical entries in `data/dict/*.lst`,
joining continuation lines and ignoring full-line comments, layout and order.
File membership, multiplicity and inline comments matter. An edit counts as
one removal and one addition. Inspect the linked commit comparison even when
both are zero, since an affix or generator change can affect expanded forms.

## Operator switch and rollback

Only the activation owner runs these commands, after the recording window.
Stage the verified candidate locally on **each** host. Set `CANDIDATE` to that
copy and `TARGET` to the absolute active VESUM path on that host. Use the
product environment from the merged checkout. Quiesce readers and writers and
check there is no outstanding SQLite journal or WAL. Keep the backup path
from each activation receipt separate. The activation tool recomputes the
canonical digest, checks counts and probes, backs up the old database and
replaces it atomically. Check fresh readers before resuming work.

```bash
"${PRODUCT_PYTHON:?}" -m scripts.rag.activate_vesum_db --shadow "${CANDIDATE:?}" --target "${TARGET:?}"
```

For rollback set `BACKUP` to that host's timestamped `backup_path` from the
receipt, verify it against the pre-switch checksum and run the following.

```bash
"${PRODUCT_PYTHON:?}" -m scripts.rag.activate_vesum_db --rollback "${BACKUP:?}" --target "${TARGET:?}"
```
