/** The vector files, in name order. */
export declare const VECTOR_FILES: readonly string[];
/** The vector files, in name order: file name => JSON text. */
export declare function vectors(): Map<string, string>;
/** The JSON Schema of a vector file. */
export declare function schema(): string;
/** The grammar, ISO/IEC 14977 EBNF. */
export declare function grammar(): string;
