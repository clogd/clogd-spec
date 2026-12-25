package io.github.clogd.spec;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;

class ClogdSpecTest {
    /** Every built file is listed: conformance/build.py writes one JSON file per YAML file. */
    @Test
    void everyBuiltFileIsListed() throws IOException {
        try (Stream<Path> files = Files.list(Path.of("..", "..", "conformance", "vectors"))) {
            var built = files.map(p -> p.getFileName().toString())
                    .filter(n -> n.endsWith(".json")).sorted().collect(Collectors.toList());
            assertEquals(built, ClogdSpec.VECTOR_FILES);
        }
    }

    @Test
    void everyFileIsAJsonArray() {
        ClogdSpec.vectors().forEach((name, json) -> assertTrue(json.strip().startsWith("["), name));
        assertTrue(ClogdSpec.schema().contains("CLOGD conformance vectors"));
        assertTrue(ClogdSpec.grammar().contains("Compact Log Directives"));
    }
}
