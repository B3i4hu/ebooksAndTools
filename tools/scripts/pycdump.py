from types import CodeType
import struct, time, marshal, dis
import sys

FIELD_SIZE = 4

def dump(code_obj):
    frames = []

    def ddump(code_obj):
        for const in code_obj.co_consts:
            if isinstance(const, CodeType):
                ddump(const)
        frames.append((code_obj.co_filename, code_obj.co_firstlineno, code_obj))

    ddump(code_obj)
    frames.sort(key=lambda tpl: tpl[1])
    return frames


def main(fname, output=sys.stdout):
    with open(fname, "rb") as infile:
        magic_number = infile.read(FIELD_SIZE)
        bit_field = infile.read(FIELD_SIZE)
        moddate = infile.read(FIELD_SIZE)
        source_size = infile.read(FIELD_SIZE)

        modtime = time.asctime(time.localtime(struct.unpack("=L", moddate)[0]))
        source_size, = struct.unpack("=L", source_size)

        print(f"File name    : {fname}")
        print(f"Magic number : {magic_number}")
        print(f"Bit field    : {bit_field}")
        print(f"Source size  : {source_size}")
        print(f"Modification time: {modtime}")
        code_obj = marshal.load(infile)
        frames = dump(code_obj)

        for tpl in frames:
            try:
                dis.disassemble(tpl[2], file=output)
            except Exception as e:
                print(f"[-] Invalid code object: {tpl[2]}\n", file=output)
                print(f"[-] Error disassembling {tpl}: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"PycDump: Convert the pyc file to opcode.\n\tUsage: {sys.argv[0]} <filename.pyc> [output_file]", file=sys.stderr)
        sys.exit(1)
    output_file = sys.stdout
    if len(sys.argv) == 3:
        output_file = open(sys.argv[2], 'w')
    main(sys.argv[1], output=output_file)
