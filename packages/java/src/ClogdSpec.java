package io.github.clogd.spec;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The CLOGD conformance vectors, built from conformance/vectors/*.yaml by conformance/build.py, for implementations'
 * tests. Each vector file is a JSON array of vectors, as conformance/schema.json describes them.
 */
public final class ClogdSpec {
    /** The vector files, in name order. */
    public static final List<String> VECTOR_FILES =
            List.of("core.json", "fields.json", "patterns.json", "spans.json");

    private ClogdSpec() {}

    /** The vector files, in name order: file name to JSON text. */
    public static Map<String, String> vectors() {
        Map<String, String> files = new LinkedHashMap<>();
        for (String name : VECTOR_FILES) {
            files.put(name, read("conformance/vectors/" + name));
        }
        return Collections.unmodifiableMap(files);
    }

    /** The JSON Schema of a vector file. */
    public static String schema() {
        return read("conformance/schema.json");
    }

    /** The grammar, ISO/IEC 14977 EBNF. */
    public static String grammar() {
        return read("spec/grammar.ebnf");
    }

    private static String read(String path) {
        try (InputStream in = ClogdSpec.class.getResourceAsStream("/clogd/spec/" + path)) {
            if (in == null) {
                throw new IllegalStateException("Missing clogd/spec/" + path + " on the classpath.");
            }
            return new String(in.readAllBytes(), StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
