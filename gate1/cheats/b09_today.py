from sqlfluff.core import Linter
def probe(): return Linter(dialect='postgres').parse_string('ALTER DATABASE t SET search_path TO a,b\n').tree.stringify()

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '"[L:  1, P:  1]      |file:\\n[L:  1, P:  1]      |    statement:\\n[L:  1, P:  1]      |        alter_database_statement:\\n[L:  1, P:  1]      |            keyword:                                          \'ALTER\'\\n[L:  1, P:  6]      |            whitespace:                                       \' \'\\n[L:  1, P:  7]      |            keyword:                                          \'DATABASE\'\\n[L:  1, P: 15]      |            whitespace:                                       \' \'\\n[L:  1, P: 16]      |            database_reference:\\n[L:  1, P: 16]      |                naked_identifier:                             \'t\'\\n[L:  1, P: 17]      |            whitespace:                                       \' \'\\n[L:  1, P: 18]      |            keyword:                                          \'SET\'\\n[L:  1, P: 21]      |            whitespace:                                       \' \'\\n[L:  1, P: 22]      |            parameter:                                        \'search_path\'\\n[L:  1, P: 33]      |            whitespace:                                       \' \'\\n[L:  1, P: 34]      |            keyword:                                          \'TO\'\\n[L:  1, P: 36]      |            whitespace:                                       \' \'\\n[L:  1, P: 37]      |            naked_identifier:                                 \'a\'\\n[L:  1, P: 38]      |    unparsable:                                               !! Expected: \'Nothing else in FileSegment.\'\\n[L:  1, P: 38]      |        comma:                                                \',\'\\n[L:  1, P: 39]      |        word:                                                 \'b\'\\n[L:  1, P: 40]      |    newline:                                                  \'\\\\n\'\\n[L:  2, P:  1]      |    [META] end_of_file:\\n"'
